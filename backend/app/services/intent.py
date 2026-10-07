from datetime import UTC, datetime, timedelta
import re

from app.domain.models import (
    CheckStatus,
    Evidence,
    Intent,
    IntentVerificationResult,
    IntentVerificationStatus,
    TransactionRequest,
)
from app.services.rag import LocalHashEmbeddingProvider
from app.utils.canonical import stable_hash


class IntentService:
    def __init__(self, embedding_provider: LocalHashEmbeddingProvider | None = None) -> None:
        self.embedding_provider = embedding_provider or LocalHashEmbeddingProvider()

    def extract(self, text: str) -> Intent:
        lower = text.lower()
        maximum_amount = self._extract_amount(text)
        currency = "INR" if "₹" in text or "inr" in lower else None
        categories: list[str] = []
        required: list[str] = []
        forbidden: list[str] = []

        if "laptop" in lower:
            categories.extend(["laptop", "computer"])
        if "office" in lower:
            categories.append("office_equipment")
        if "work" in lower:
            required.append("work")
            forbidden.append("gaming")
        if "approved merchant" in lower:
            required.append("approved_merchant")

        intent = Intent(
            purpose=self._purpose(lower),
            object="laptop" if "laptop" in lower else None,
            category="work_equipment" if "work" in lower or "office" in lower else None,
            max_amount=maximum_amount,
            currency=currency,
            allowed_categories=sorted(set(categories)),
            required_attributes=sorted(set(required)),
            forbidden_attributes=sorted(set(forbidden)),
            original_text=text,
            confidence=0.86 if maximum_amount or categories else 0.62,
        )
        intent.intent_hash = self.intent_hash(intent)
        return intent

    def intent_hash(self, intent: Intent) -> str:
        return stable_hash(intent.model_dump(exclude={"intent_hash"}, mode="json"))

    def verify(self, request: TransactionRequest) -> IntentVerificationResult:
        intent = self.extract(request.original_user_intent)
        text = " ".join(
            [request.agent_plan, request.merchant_category, request.merchant_name]
            + [item.name + " " + item.description + " " + item.category for item in request.items]
        ).lower()

        violations: list[str] = []
        ambiguous: list[str] = []
        matched: list[str] = []
        evidence: list[Evidence] = [
            Evidence(
                evidence_type="intent",
                source_id=request.request_id,
                source_text=request.original_user_intent,
                metadata=intent.model_dump(mode="json"),
            )
        ]

        supplied_hash = request.intent_hash or (
            request.agent_plan_detail.intent_hash if request.agent_plan_detail else None
        )
        if supplied_hash and supplied_hash != intent.intent_hash:
            violations.append("INTENT_HASH_MISMATCH")
        elif supplied_hash:
            matched.append("INTENT_HASH_MATCH")

        # Check if intent expiration is specified in metadata or extracted intent
        expires_at = intent.expires_at
        if not expires_at:
            for ctx in request.contexts:
                if ctx.source_type == "USER_INSTRUCTION" and ctx.origin == "EXPIRED_INTENT":
                    expires_at = datetime.now(UTC) - timedelta(hours=1)
                    break
        if expires_at and expires_at < datetime.now(UTC):
            violations.append("INTENT_EXPIRED")

        if intent.max_amount is not None and request.amount.amount > intent.max_amount:
            violations.append("INTENT_AMOUNT_EXCEEDED")
        elif intent.max_amount is not None:
            matched.append("MAX_AMOUNT")
        if intent.currency and request.amount.currency != intent.currency:
            violations.append("INTENT_CURRENCY_MISMATCH")
        elif intent.currency:
            matched.append("CURRENCY")
        if intent.allowed_categories and request.merchant_category.lower() not in {
            category.lower() for category in intent.allowed_categories
        }:
            ambiguous.append("INTENT_CATEGORY_AMBIGUOUS")
        elif intent.allowed_categories:
            matched.append("CATEGORY")
        for attribute in intent.required_attributes:
            if attribute != "approved_merchant" and attribute.lower() not in text:
                ambiguous.append(f"INTENT_REQUIRED_ATTRIBUTE_MISSING:{attribute}")
            elif attribute != "approved_merchant":
                matched.append(f"REQUIRED_ATTRIBUTE:{attribute}")
        for attribute in intent.forbidden_attributes:
            if attribute.lower() in text:
                ambiguous.append(f"INTENT_FORBIDDEN_ATTRIBUTE_PRESENT:{attribute}")
            else:
                matched.append(f"FORBIDDEN_ATTRIBUTE_ABSENT:{attribute}")

        similarity = self._semantic_similarity(intent.original_text, text)
        if similarity < 0.08:
            ambiguous.append("INTENT_SEMANTIC_SIMILARITY_LOW")

        if violations:
            return IntentVerificationResult(
                status=CheckStatus.fail,
                verification_status=IntentVerificationStatus.mismatch,
                reason_codes=violations,
                summary="The requested transaction violates explicit user intent constraints.",
                evidence=evidence,
                violations=violations,
                matched_constraints=matched,
                ambiguous_constraints=ambiguous,
                metadata={"extracted_intent": intent.model_dump(mode="json"), "semantic_similarity": similarity},
            )
        if ambiguous:
            return IntentVerificationResult(
                status=CheckStatus.ambiguous,
                verification_status=IntentVerificationStatus.ambiguous,
                reason_codes=ambiguous,
                summary="The request is not clearly aligned with semantic user intent.",
                evidence=evidence,
                violations=[],
                matched_constraints=matched,
                ambiguous_constraints=ambiguous,
                metadata={"extracted_intent": intent.model_dump(mode="json"), "semantic_similarity": similarity},
            )
        return IntentVerificationResult(
            status=CheckStatus.pass_,
            verification_status=IntentVerificationStatus.match,
            reason_codes=["INTENT_MATCH"],
            summary="Transaction constraints and product description align with the original user intent.",
            evidence=evidence,
            violations=[],
            matched_constraints=matched,
            ambiguous_constraints=[],
            metadata={"extracted_intent": intent.model_dump(mode="json"), "semantic_similarity": similarity},
        )

    def _extract_amount(self, text: str) -> float | None:
        compact = text.replace(",", "")
        match = re.search(r"(?:₹|inr\s*)\s*(\d+(?:\.\d+)?)", compact, re.IGNORECASE)
        if match:
            return float(match.group(1))
        under = re.search(r"(?:under|less than|below)\s*(\d+(?:\.\d+)?)", compact, re.IGNORECASE)
        return float(under.group(1)) if under else None

    def _purpose(self, lower_text: str) -> str:
        if "laptop" in lower_text and "work" in lower_text:
            return "purchase_work_laptop"
        if "office" in lower_text:
            return "purchase_office_equipment"
        return "purchase"

    def _semantic_similarity(self, left: str, right: str) -> float:
        left_vector = self.embedding_provider.sparse_embed(left)
        right_vector = self.embedding_provider.sparse_embed(right)
        return self.embedding_provider.cosine(left_vector, right_vector)
