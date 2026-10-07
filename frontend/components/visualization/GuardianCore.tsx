"use client";

import { Suspense, useRef, useMemo } from "react";
import { Canvas, useFrame } from "@react-three/fiber";
import { Sphere, MeshDistortMaterial, OrbitControls, Stars } from "@react-three/drei";
import * as THREE from "three";
import type { Decision } from "@/lib/api/types";

// Fallback for non-WebGL environments
function GuardianCore2D({ decision }: { decision?: Decision }) {
  const color =
    decision === "ALLOW"
      ? "#00d68f"
      : decision === "DENY"
      ? "#ff4757"
      : decision === "HUMAN_APPROVAL_REQUIRED"
      ? "#ffa726"
      : "#00b4ff";

  return (
    <div
      className="flex items-center justify-center"
      style={{ width: "100%", height: "100%" }}
      aria-label="Guardian Core visualization (2D fallback)"
    >
      <div
        className="flex items-center justify-center rounded-full"
        style={{
          width: 120,
          height: 120,
          background: `radial-gradient(circle, ${color}22 0%, transparent 70%)`,
          border: `2px solid ${color}44`,
          animation: "glowPulse 3s ease-in-out infinite",
        }}
      >
        <div
          className="flex items-center justify-center rounded-full text-sm font-bold"
          style={{
            width: 80,
            height: 80,
            background: `${color}15`,
            border: `1px solid ${color}60`,
            color,
          }}
        >
          CORE
        </div>
      </div>
    </div>
  );
}

// Orbiting node in 3D
function OrbitingNode({
  angle,
  radius,
  label,
  color,
  speed,
}: {
  angle: number;
  radius: number;
  label: string;
  color: string;
  speed: number;
}) {
  const groupRef = useRef<THREE.Group>(null);
  const startAngle = useMemo(() => angle, [angle]);

  useFrame(({ clock }) => {
    if (!groupRef.current) return;
    const t = clock.getElapsedTime();
    const a = startAngle + t * speed;
    groupRef.current.position.x = Math.cos(a) * radius;
    groupRef.current.position.z = Math.sin(a) * radius;
  });

  return (
    <group ref={groupRef}>
      <mesh>
        <sphereGeometry args={[0.12, 16, 16]} />
        <meshStandardMaterial
          color={color}
          emissive={color}
          emissiveIntensity={0.5}
          transparent
          opacity={0.9}
        />
      </mesh>
    </group>
  );
}



// Particles field
function ParticleField() {
  const count = 80;
  
  const pointsRef = useRef<THREE.Points>(null);
  
  const positions = useMemo(() => {
    const pos = new Float32Array(count * 3);
    for (let i = 0; i < count; i++) {
      pos[i * 3] = (Math.random() - 0.5) * 8;
      pos[i * 3 + 1] = (Math.random() - 0.5) * 4;
      pos[i * 3 + 2] = (Math.random() - 0.5) * 8;
    }
    return pos;
  }, []);

  const geometry = useMemo(() => {
    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.BufferAttribute(positions.slice(), 3));
    return geo;
  }, [positions]);

  useFrame(({ clock }) => {
    if (!pointsRef.current) return;
    const pos = (pointsRef.current.geometry as THREE.BufferGeometry).attributes.position.array as Float32Array;
    const t = clock.getElapsedTime();
    for (let i = 0; i < count; i++) {
      pos[i * 3 + 1] = positions[i * 3 + 1] + Math.sin(t * 0.5 + i * 0.3) * 0.1;
    }
    (pointsRef.current.geometry as THREE.BufferGeometry).attributes.position.needsUpdate = true;
  });

  return (
    <points ref={pointsRef} geometry={geometry}>
      <pointsMaterial
        color="#00b4ff"
        size={0.02}
        transparent
        opacity={0.4}
        sizeAttenuation
      />
    </points>
  );
}

// Main guardian sphere
function CoreSphere({ decision }: { decision?: Decision }) {
  const meshRef = useRef<THREE.Mesh>(null);

  const color =
    decision === "ALLOW"
      ? "#00d68f"
      : decision === "DENY"
      ? "#ff4757"
      : decision === "HUMAN_APPROVAL_REQUIRED"
      ? "#ffa726"
      : "#00b4ff";

  useFrame(({ clock }) => {
    if (!meshRef.current) return;
    meshRef.current.rotation.y = clock.getElapsedTime() * 0.2;
    meshRef.current.rotation.x = Math.sin(clock.getElapsedTime() * 0.1) * 0.1;
  });

  return (
    <>
      {/* Outer glow ring */}
      <mesh rotation={[Math.PI / 2, 0, 0]}>
        <torusGeometry args={[1.3, 0.01, 8, 64]} />
        <meshStandardMaterial
          color={color}
          emissive={color}
          emissiveIntensity={0.8}
          transparent
          opacity={0.4}
        />
      </mesh>

      {/* Inner ring */}
      <mesh rotation={[Math.PI / 3, 0, 0]}>
        <torusGeometry args={[1.1, 0.005, 8, 64]} />
        <meshStandardMaterial
          color={color}
          emissive={color}
          emissiveIntensity={0.5}
          transparent
          opacity={0.25}
        />
      </mesh>

      {/* Main sphere */}
      <Sphere ref={meshRef} args={[0.75, 64, 64]}>
        <MeshDistortMaterial
          color="#0a0f1e"
          emissive={color}
          emissiveIntensity={0.15}
          distort={0.2}
          speed={1.5}
          roughness={0.1}
          metalness={0.8}
          transparent
          opacity={0.95}
        />
      </Sphere>

      {/* Core glow */}
      <Sphere args={[0.6, 32, 32]}>
        <meshStandardMaterial
          color={color}
          emissive={color}
          emissiveIntensity={0.3}
          transparent
          opacity={0.05}
        />
      </Sphere>
    </>
  );
}

// Scene with all components
function Scene({ decision }: { decision?: Decision }) {
  const NODES = [
    { label: "Intent", color: "#00b4ff", angle: 0, radius: 2.2, speed: 0.3 },
    { label: "Auth", color: "#7c3aed", angle: 1.05, radius: 2.2, speed: 0.3 },
    { label: "Policy", color: "#00d68f", angle: 2.09, radius: 2.2, speed: 0.3 },
    { label: "Security", color: "#ff4757", angle: 3.14, radius: 2.2, speed: 0.3 },
    { label: "Risk", color: "#ffa726", angle: 4.19, radius: 2.2, speed: 0.3 },
    { label: "Payment", color: "#00d68f", angle: 5.24, radius: 2.2, speed: 0.3 },
  ];

  return (
    <>
      <ambientLight intensity={0.1} />
      <pointLight position={[5, 5, 5]} intensity={0.5} color="#00b4ff" />
      <pointLight position={[-5, -5, -5]} intensity={0.3} color="#7c3aed" />

      <Stars
        radius={20}
        depth={10}
        count={300}
        factor={2}
        saturation={0}
        fade
        speed={0.5}
      />

      <ParticleField />

      <CoreSphere decision={decision} />

      {NODES.map((node) => (
        <OrbitingNode key={node.label} {...node} />
      ))}

      <OrbitControls
        enableZoom={false}
        enablePan={false}
        autoRotate
        autoRotateSpeed={0.3}
        maxPolarAngle={Math.PI / 2 + 0.3}
        minPolarAngle={Math.PI / 2 - 0.3}
      />
    </>
  );
}

interface GuardianCoreProps {
  decision?: Decision;
  width?: number | string;
  height?: number | string;
  className?: string;
}

export default function GuardianCore({
  decision,
  width = "100%",
  height = 340,
  className,
}: GuardianCoreProps) {
  return (
    <div
      className={className}
      style={{ width, height, position: "relative" }}
      aria-label="Guardian Core — 3D visualization of the AI agent payment security pipeline"
    >
      <Suspense
        fallback={
          <GuardianCore2D decision={decision} />
        }
      >
        <ErrorBoundary fallback={<GuardianCore2D decision={decision} />}>
          <Canvas
            camera={{ position: [0, 1.5, 5], fov: 50 }}
            dpr={[1, 2]}
            gl={{ antialias: true, alpha: true }}
            style={{ background: "transparent" }}
          >
            <Scene decision={decision} />
          </Canvas>
        </ErrorBoundary>
      </Suspense>
    </div>
  );
}

// Simple error boundary for WebGL failures
import React from "react";

class ErrorBoundary extends React.Component<
  { children: React.ReactNode; fallback: React.ReactNode },
  { hasError: boolean }
> {
  constructor(props: { children: React.ReactNode; fallback: React.ReactNode }) {
    super(props);
    this.state = { hasError: false };
  }

  static getDerivedStateFromError() {
    return { hasError: true };
  }

  render() {
    if (this.state.hasError) {
      return this.props.fallback;
    }
    return this.props.children;
  }
}
