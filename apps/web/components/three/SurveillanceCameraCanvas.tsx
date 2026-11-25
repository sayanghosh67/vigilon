"use client";

import React, { useEffect, useRef, useState } from "react";
import { Canvas, useFrame } from "@react-three/fiber";
import { Float } from "@react-three/drei";
import * as THREE from "three";

interface CameraRigProps {
  scrollProgress: number;
  mousePos: { x: number; y: number };
  reducedMotion: boolean;
}

function ProceduralCameraRig({
  scrollProgress,
  mousePos,
  reducedMotion,
}: CameraRigProps) {
  const headRef = useRef<THREE.Group>(null);
  const ringRef = useRef<THREE.Mesh>(null);
  const lightRef = useRef<THREE.PointLight>(null);

  useFrame((state) => {
    const t = state.clock.getElapsedTime();
    if (headRef.current) {
      const targetRotY = reducedMotion
        ? 0.35
        : 0.35 + scrollProgress * Math.PI * 1.15 + mousePos.x * 0.28;
      const targetRotX = reducedMotion
        ? -0.1
        : -0.1 + mousePos.y * 0.18 + Math.sin(t * 0.6) * 0.03;

      headRef.current.rotation.y = THREE.MathUtils.lerp(
        headRef.current.rotation.y,
        targetRotY,
        0.06,
      );
      headRef.current.rotation.x = THREE.MathUtils.lerp(
        headRef.current.rotation.x,
        targetRotX,
        0.06,
      );
    }

    if (ringRef.current && !reducedMotion) {
      const mat = ringRef.current.material as THREE.MeshStandardMaterial;
      mat.emissiveIntensity = 1.1 + Math.sin(t * 2.4) * 0.45;
    }

    if (lightRef.current) {
      lightRef.current.position.x = THREE.MathUtils.lerp(
        lightRef.current.position.x,
        mousePos.x * 4.5,
        0.08,
      );
      lightRef.current.position.y = THREE.MathUtils.lerp(
        lightRef.current.position.y,
        2.2 + mousePos.y * 2.5,
        0.08,
      );
    }
  });

  return (
    <>
      <ambientLight intensity={0.42} />
      <directionalLight position={[4, 6, 5]} intensity={1.8} color="#F5F5F7" />
      <pointLight
        ref={lightRef}
        position={[0, 2.2, 3.8]}
        intensity={2.6}
        color="#36D6E7"
        distance={12}
      />
      <pointLight
        position={[-4, -2, -3]}
        intensity={1.3}
        color="#34D399"
        distance={10}
      />

      <Float
        speed={reducedMotion ? 0 : 1.5}
        rotationIntensity={reducedMotion ? 0 : 0.15}
        floatIntensity={reducedMotion ? 0 : 0.25}
      >
        <group position={[0, 0.1, 0]}>
          {/* Wall Mount Backplate */}
          <mesh position={[0, 0.9, -1.25]} rotation={[Math.PI / 2, 0, 0]}>
            <cylinderGeometry args={[0.58, 0.64, 0.16, 48]} />
            <meshStandardMaterial
              color="#151B26"
              metalness={0.85}
              roughness={0.28}
            />
          </mesh>

          {/* Precision Articulated Arm */}
          <mesh position={[0, 0.65, -0.78]} rotation={[0.45, 0, 0]}>
            <cylinderGeometry args={[0.14, 0.17, 1.05, 32]} />
            <meshStandardMaterial
              color="#1D2534"
              metalness={0.88}
              roughness={0.25}
            />
          </mesh>

          {/* Gimbal Joint */}
          <mesh position={[0, 0.25, -0.36]}>
            <sphereGeometry args={[0.24, 32, 32]} />
            <meshStandardMaterial
              color="#0D1119"
              metalness={0.9}
              roughness={0.2}
            />
          </mesh>

          {/* Rotating Camera Head Assembly */}
          <group ref={headRef} position={[0, 0.2, -0.2]}>
            {/* Main Anodized Chassis */}
            <mesh rotation={[Math.PI / 2, 0, 0]} position={[0, 0, 0.35]}>
              <cylinderGeometry args={[0.46, 0.43, 1.18, 48]} />
              <meshStandardMaterial
                color="#151B26"
                metalness={0.82}
                roughness={0.26}
              />
            </mesh>

            {/* Top Sunshield / Visor */}
            <mesh position={[0, 0.39, 0.42]} rotation={[0.04, 0, 0]}>
              <boxGeometry args={[0.78, 0.1, 1.24]} />
              <meshStandardMaterial
                color="#0B0F17"
                metalness={0.78}
                roughness={0.32}
              />
            </mesh>

            {/* Cooling Fins */}
            {[-0.25, -0.05, 0.15].map((zPos, i) => (
              <mesh
                key={i}
                rotation={[Math.PI / 2, 0, 0]}
                position={[0, 0, zPos]}
              >
                <torusGeometry args={[0.46, 0.018, 12, 48]} />
                <meshStandardMaterial
                  color="#242E40"
                  metalness={0.9}
                  roughness={0.2}
                />
              </mesh>
            ))}

            {/* Front Machined Bezel */}
            <mesh rotation={[Math.PI / 2, 0, 0]} position={[0, 0, 0.96]}>
              <cylinderGeometry args={[0.47, 0.47, 0.12, 48]} />
              <meshStandardMaterial
                color="#080A0F"
                metalness={0.92}
                roughness={0.18}
              />
            </mesh>

            {/* Emerald Telemetry Status Ring */}
            <mesh ref={ringRef} position={[0, 0, 1.025]}>
              <torusGeometry args={[0.37, 0.014, 16, 64]} />
              <meshStandardMaterial
                color="#34D399"
                emissive="#34D399"
                emissiveIntensity={1.2}
                roughness={0.2}
              />
            </mesh>

            {/* Inner Optical Barrel */}
            <mesh rotation={[Math.PI / 2, 0, 0]} position={[0, 0, 0.97]}>
              <cylinderGeometry args={[0.3, 0.28, 0.14, 48]} />
              <meshStandardMaterial
                color="#05070B"
                metalness={0.95}
                roughness={0.12}
              />
            </mesh>

            {/* Coated Optical Glass Lens */}
            <mesh position={[0, 0, 1.03]}>
              <sphereGeometry
                args={[0.24, 40, 40, 0, Math.PI * 2, 0, Math.PI / 3]}
              />
              <meshPhysicalMaterial
                color="#0B2230"
                emissive="#36D6E7"
                emissiveIntensity={0.22}
                metalness={0.1}
                roughness={0.05}
                transmission={0.65}
                thickness={0.5}
                ior={1.52}
                clearcoat={1}
              />
            </mesh>

            {/* Subtle Cyan Sensor Core */}
            <mesh position={[0, 0, 0.98]}>
              <circleGeometry args={[0.09, 32]} />
              <meshStandardMaterial
                color="#36D6E7"
                emissive="#36D6E7"
                emissiveIntensity={1.6}
              />
            </mesh>
          </group>
        </group>
      </Float>
    </>
  );
}

export function SurveillanceCameraCanvas({
  scrollProgress = 0,
}: {
  scrollProgress?: number;
}) {
  const [mousePos, setMousePos] = useState({ x: 0, y: 0 });
  const [reducedMotion, setReducedMotion] = useState(false);
  const [webglReady, setWebglReady] = useState(true);

  useEffect(() => {
    const mq = window.matchMedia("(prefers-reduced-motion: reduce)");
    const handler = (e: MediaQueryListEvent) => setReducedMotion(e.matches);
    mq.addEventListener("change", handler);

    const initialCheck = window.requestAnimationFrame(() => {
      setReducedMotion(mq.matches);
      try {
        const canvas = document.createElement("canvas");
        const gl = canvas.getContext("webgl2") || canvas.getContext("webgl");
        if (!gl) setWebglReady(false);
      } catch {
        setWebglReady(false);
      }
    });

    const onMove = (e: MouseEvent) => {
      const x = (e.clientX / window.innerWidth) * 2 - 1;
      const y = -((e.clientY / window.innerHeight) * 2 - 1);
      setMousePos({ x, y });
    };
    window.addEventListener("mousemove", onMove, { passive: true });
    return () => {
      window.cancelAnimationFrame(initialCheck);
      mq.removeEventListener("change", handler);
      window.removeEventListener("mousemove", onMove);
    };
  }, []);

  if (!webglReady) {
    return (
      <div className="flex h-full w-full items-center justify-center rounded-3xl border border-white/10 bg-[#151B26]/60 p-8">
        <div className="text-center">
          <div className="mx-auto mb-4 h-20 w-20 rounded-full border-2 border-[#36D6E7]/50 bg-[#080A0F] shadow-[0_0_40px_rgba(54,214,231,0.2)]" />
          <p className="text-xs tracking-widest text-[#F5F5F7]/60 uppercase">
            Optical Hardware Node
          </p>
        </div>
      </div>
    );
  }

  return (
    <div
      className="relative h-full w-full"
      aria-label="Interactive 3D VIGILON surveillance camera model"
    >
      <Canvas
        dpr={[1, 2]}
        camera={{ position: [0, 0.35, 3.6], fov: 38 }}
        gl={{
          antialias: true,
          alpha: true,
          powerPreference: "high-performance",
        }}
      >
        <ProceduralCameraRig
          scrollProgress={scrollProgress}
          mousePos={mousePos}
          reducedMotion={reducedMotion}
        />
      </Canvas>
    </div>
  );
}
