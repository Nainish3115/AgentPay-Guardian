import re

from app.domain.models import CheckStatus, ComponentResult, Evidence, Intent, TransactionRequest


class IntentService:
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

        return Intent(
            purpose=self._purpose(lower),
            object="laptop" if "laptop" in lower else None,
            maximum_amount=maximum_amount,
            currency=currency,
            allowed_categories=sorted(set(categories)),
            required_attributes=sorted(set(required)),
            forbidden_attributes=sorted(set(forbidden)),
            original_text=text,
            confidence=0.86 if maximum_amount or categories else 0.62,
        )

    def verify(self, request: TransactionRequest) -> ComponentResult:
        intent = self.extract(request.original_user_intent)
        text = " ".join(
            [request.agent_plan, request.merchant_category, request.merchant_name]
            + [item.name + " " + item.description + " " + item.category for item in request.items]
        ).lower()

        violations: list[str] = []
        ambiguous: list[str] = []
        evidence: list[Evidence] = [
            Evidence(
                evidence_type="intent",
                source_id=request.request_id,
                source_text=request.original_user_intent,
                metadata=intent.model_dump(mode="json"),
            )
        ]

        if intent.maximum_amount is not None and request.amount.amount > intent.maximum_amount:
            violations.append("INTENT_AMOUNT_EXCEEDED")
        if intent.currency and request.amount.currency != intent.currency:
            violations.append("INTENT_CURRENCY_MISMATCH")
        if intent.allowed_categories and request.merchant_category.lower() not in {
            category.lower() for category in intent.allowed_categories
        }:
            ambiguous.append("INTENT_CATEGORY_AMBIGUOUS")
        for attribute in intent.required_attributes:
            if attribute != "approved_merchant" and attribute.lower() not in text:
                ambiguous.append(f"INTENT_REQUIRED_ATTRIBUTE_MISSING:{attribute}")
        for attribute in intent.forbidden_attributes:
            if attribute.lower() in text:
                ambiguous.append(f"INTENT_FORBIDDEN_ATTRIBUTE_PRESENT:{attribute}")

        if violations:
            return ComponentResult(
                status=CheckStatus.fail,
                reason_codes=violations,
                summary="The requested transaction violates explicit user intent constraints.",
                evidence=evidence,
                metadata={"extracted_intent": intent.model_dump(mode="json")},
            )
        if ambiguous:
            return ComponentResult(
                status=CheckStatus.ambiguous,
                reason_codes=ambiguous,
                summary="The request is not clearly aligned with semantic user intent.",
                evidence=evidence,
                metadata={"extracted_intent": intent.model_dump(mode="json")},
            )
        return ComponentResult(
            status=CheckStatus.pass_,
            reason_codes=["INTENT_MATCH"],
            summary="Transaction constraints and product description align with the original user intent.",
            evidence=evidence,
            metadata={"extracted_intent": intent.model_dump(mode="json")},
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

