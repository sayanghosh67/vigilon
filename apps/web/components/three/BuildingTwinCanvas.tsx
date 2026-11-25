"use client";

import React, { useRef } from "react";
import { Canvas, useFrame } from "@react-three/fiber";
import { OrbitControls } from "@react-three/drei";
import * as THREE from "three";

export interface FloorTelemetry {
  floor: number;
  label: string;
  cameras: number;
  zone: string;
  status: "Normal" | "Monitored";
}

export const ILLUSTRATIVE_FLOORS: FloorTelemetry[] = [
  {
    floor: 5,
    label: "Level 05 · Penthouse & Roof",
    cameras: 2,
    zone: "North Terrace & Stairwell",
    status: "Monitored",
  },
  {
    floor: 4,
    label: "Level 04 · Residential",
    cameras: 3,
    zone: "East/West Corridors",
    status: "Normal",
  },
  {
    floor: 3,
    label: "Level 03 · Residential",
    cameras: 3,
    zone: "Central Lobby & Lift",
    status: "Monitored",
  },
  {
    floor: 2,
    label: "Level 02 · Residential",
    cameras: 2,
    zone: "Corridor & Fire Exit",
    status: "Normal",
  },
  {
    floor: 1,
    label: "Level 01 · Ground Lobby",
    cameras: 4,
    zone: "Main Entry & Garage Gate",
    status: "Monitored",
  },
];

function BuildingMesh({
  selectedFloor,
  onSelectFloor,
}: {
  selectedFloor: number;
  onSelectFloor: (floor: number) => void;
}) {
  const groupRef = useRef<THREE.Group>(null);

  useFrame((_, delta) => {
    if (groupRef.current) {
      groupRef.current.rotation.y += delta * 0.12;
    }
  });

  return (
    <group ref={groupRef} position={[0, -0.3, 0]}>
      {/* Base Plinth */}
      <mesh position={[0, -1.55, 0]}>
        <boxGeometry args={[3.1, 0.18, 2.5]} />
        <meshStandardMaterial color="#0D1119" metalness={0.8} roughness={0.3} />
      </mesh>

      {ILLUSTRATIVE_FLOORS.map((item) => {
        const y = (item.floor - 3) * 0.58;
        const isSelected = selectedFloor === item.floor;
        return (
          <group
            key={item.floor}
            position={[0, y, 0]}
            onClick={(e) => {
              e.stopPropagation();
              onSelectFloor(item.floor);
            }}
          >
            {/* Floor Glass Volume */}
            <mesh>
              <boxGeometry args={[2.3, 0.44, 1.75]} />
              <meshPhysicalMaterial
                color={isSelected ? "#36D6E7" : "#151B26"}
                emissive={isSelected ? "#36D6E7" : "#080A0F"}
                emissiveIntensity={isSelected ? 0.28 : 0.05}
                metalness={0.35}
                roughness={0.2}
                transparent
                opacity={isSelected ? 0.88 : 0.78}
              />
            </mesh>

            {/* Floor Structural Slab */}
            <mesh position={[0, -0.24, 0]}>
              <boxGeometry args={[2.42, 0.06, 1.86]} />
              <meshStandardMaterial
                color={isSelected ? "#36D6E7" : "#273246"}
                emissive={isSelected ? "#36D6E7" : "#000000"}
                emissiveIntensity={isSelected ? 0.5 : 0}
                metalness={0.85}
                roughness={0.2}
              />
            </mesh>

            {/* Mounted Camera Node Indicator */}
            <mesh position={[1.21, 0.08, 0.9]}>
              <sphereGeometry args={[0.07, 16, 16]} />
              <meshStandardMaterial
                color={isSelected ? "#34D399" : "#36D6E7"}
                emissive={isSelected ? "#34D399" : "#36D6E7"}
                emissiveIntensity={isSelected ? 1.8 : 0.9}
              />
            </mesh>
          </group>
        );
      })}
    </group>
  );
}

export function BuildingTwinCanvas({
  selectedFloor,
  onSelectFloor,
}: {
  selectedFloor: number;
  onSelectFloor: (floor: number) => void;
}) {
  return (
    <div
      className="h-full w-full"
      aria-label="Interactive 3D apartment building digital twin"
    >
      <Canvas
        dpr={[1, 2]}
        camera={{ position: [3.8, 1.6, 4.4], fov: 38 }}
        gl={{ antialias: true, alpha: true }}
      >
        <ambientLight intensity={0.55} />
        <directionalLight
          position={[5, 8, 5]}
          intensity={1.5}
          color="#F5F5F7"
        />
        <pointLight position={[-4, 3, 4]} intensity={1.8} color="#36D6E7" />
        <BuildingMesh
          selectedFloor={selectedFloor}
          onSelectFloor={onSelectFloor}
        />
        <OrbitControls
          enableZoom={false}
          enablePan={false}
          minPolarAngle={Math.PI / 4}
          maxPolarAngle={Math.PI / 2}
        />
      </Canvas>
    </div>
  );
}
