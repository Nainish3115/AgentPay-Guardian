"use client";

import { Suspense, useRef, useMemo } from "react";
import React from "react";
import { Canvas, useFrame } from "@react-three/fiber";
import { Sphere, OrbitControls, Stars, Line } from "@react-three/drei";
import * as THREE from "three";

// Fallback 2D
function SecurityNetwork2D({ hasThreats }: { hasThreats: boolean }) {
  const color = hasThreats ? "#ff4757" : "#00d68f";
  return (
    <div
      className="flex items-center justify-center"
      style={{ width: "100%", height: "100%" }}
      aria-label="Security network visualization (2D fallback)"
    >
      <div
        className="flex items-center justify-center rounded-full"
        style={{
          width: 120,
          height: 120,
          background: `radial-gradient(circle, ${color}22, transparent 70%)`,
          border: `2px solid ${color}44`,
          animation: "glowPulse 2s ease-in-out infinite",
        }}
      >
        <div
          className="flex items-center justify-center rounded-full text-xs font-bold"
          style={{
            width: 80,
            height: 80,
            background: `${color}15`,
            border: `1px solid ${color}60`,
            color,
          }}
        >
          GUARD
        </div>
      </div>
    </div>
  );
}

// Node in network
function NetworkNode({
  position,
  color,
  size = 0.12,
  pulse = false,
}: {
  position: [number, number, number];
  color: string;
  size?: number;
  pulse?: boolean;
}) {
  const meshRef = useRef<THREE.Mesh>(null);

  useFrame(({ clock }) => {
    if (!meshRef.current || !pulse) return;
    const s = 1 + Math.sin(clock.getElapsedTime() * 2) * 0.15;
    meshRef.current.scale.setScalar(s);
  });

  return (
    <mesh ref={meshRef} position={position}>
      <sphereGeometry args={[size, 16, 16]} />
      <meshStandardMaterial
        color={color}
        emissive={color}
        emissiveIntensity={0.6}
        transparent
        opacity={0.9}
      />
    </mesh>
  );
}

// The security network scene
function SecurityScene({ hasThreats }: { hasThreats: boolean }) {
  const centerColor = hasThreats ? "#ff4757" : "#00d68f";

  // Node configurations
  const nodes = useMemo(
    () => [
      { pos: [0, 0, 0] as [number, number, number], color: centerColor, size: 0.25, label: "Guardian", pulse: true },
      { pos: [-2, 0.5, 0] as [number, number, number], color: "#7c3aed", size: 0.12, label: "Agent 1" },
      { pos: [-2, -0.5, -1] as [number, number, number], color: "#7c3aed", size: 0.12, label: "Agent 2" },
      { pos: [2, 0.5, 0] as [number, number, number], color: "#00b4ff", size: 0.12, label: "Payment" },
      { pos: [2, -0.5, -1] as [number, number, number], color: "#00b4ff", size: 0.12, label: "Merchant" },
      { pos: [0, 1.5, 0] as [number, number, number], color: "#ffa726", size: 0.1, label: "Policy" },
      { pos: [0, -1.5, 0] as [number, number, number], color: "#00d68f", size: 0.1, label: "Audit" },
      ...(hasThreats
        ? [
            { pos: [-3, 1, -1] as [number, number, number], color: "#ff4757", size: 0.15, label: "Threat", pulse: true },
          ]
        : []),
    ],
    [hasThreats, centerColor]
  );

  // Connection lines from center to each node
  const connections = useMemo(
    () =>
      nodes.slice(1).map((node) => ({
        points: [new THREE.Vector3(0, 0, 0), new THREE.Vector3(...node.pos)] as [THREE.Vector3, THREE.Vector3],
        color: node.color,
      })),
    [nodes]
  );

  const groupRef = useRef<THREE.Group>(null);

  useFrame(({ clock }) => {
    if (!groupRef.current) return;
    groupRef.current.rotation.y = clock.getElapsedTime() * 0.1;
  });

  return (
    <>
      <ambientLight intensity={0.15} />
      <pointLight position={[3, 3, 3]} intensity={0.4} color={centerColor} />
      <pointLight position={[-3, -3, -3]} intensity={0.2} color="#7c3aed" />

      <Stars radius={15} depth={8} count={200} factor={1.5} saturation={0} fade speed={0.3} />

      <group ref={groupRef}>
        {nodes.map((node, i) => (
          <NetworkNode
            key={i}
            position={node.pos}
            color={node.color}
            size={node.size}
            pulse={node.pulse}
          />
        ))}

        {connections.map((conn, i) => (
          <Line
            key={i}
            points={conn.points}
            color={conn.color}
            lineWidth={0.5}
            transparent
            opacity={0.2}
          />
        ))}
      </group>

      <OrbitControls
        enableZoom={false}
        enablePan={false}
        autoRotate
        autoRotateSpeed={0.5}
        maxPolarAngle={Math.PI / 2 + 0.4}
        minPolarAngle={Math.PI / 2 - 0.4}
      />
    </>
  );
}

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
    if (this.state.hasError) return this.props.fallback;
    return this.props.children;
  }
}

interface SecurityNetworkProps {
  height?: number;
  hasThreats?: boolean;
}

export default function SecurityNetwork({
  height = 280,
  hasThreats = false,
}: SecurityNetworkProps) {
  return (
    <div style={{ width: "100%", height }} aria-label="Security trust boundary network visualization">
      <Suspense fallback={<SecurityNetwork2D hasThreats={hasThreats} />}>
        <ErrorBoundary fallback={<SecurityNetwork2D hasThreats={hasThreats} />}>
          <Canvas
            camera={{ position: [0, 2, 5], fov: 50 }}
            dpr={[1, 2]}
            gl={{ antialias: true, alpha: true }}
            style={{ background: "transparent" }}
          >
            <SecurityScene hasThreats={hasThreats} />
          </Canvas>
        </ErrorBoundary>
      </Suspense>
    </div>
  );
}
