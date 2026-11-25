"use client";

import React, { useEffect, useRef } from "react";

export function CinematicVideoBackdrop() {
  const canvasRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const mq = window.matchMedia("(prefers-reduced-motion: reduce)");
    let animId = 0;
    let isVisible = true;
    let t = 0;

    const resize = () => {
      const dpr = Math.min(window.devicePixelRatio || 1, 1.5);
      canvas.width = Math.floor(window.innerWidth * dpr);
      canvas.height = Math.floor(window.innerHeight * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    };
    resize();
    window.addEventListener("resize", resize);

    const observer = new IntersectionObserver(
      (entries) => {
        isVisible = entries[0]?.isIntersecting ?? true;
      },
      { threshold: 0.05 },
    );
    observer.observe(canvas);

    const drawFrame = () => {
      const w = window.innerWidth;
      const h = window.innerHeight;
      ctx.clearRect(0, 0, w, h);

      // Subtle atmospheric light sweeps
      const g1 = ctx.createRadialGradient(
        w * (0.68 + Math.sin(t * 0.3) * 0.06),
        h * (0.38 + Math.cos(t * 0.25) * 0.05),
        20,
        w * 0.68,
        h * 0.38,
        Math.max(w, h) * 0.55,
      );
      g1.addColorStop(0, "rgba(54, 214, 231, 0.11)");
      g1.addColorStop(0.45, "rgba(21, 27, 38, 0.18)");
      g1.addColorStop(1, "rgba(8, 10, 15, 0)");
      ctx.fillStyle = g1;
      ctx.fillRect(0, 0, w, h);

      const g2 = ctx.createRadialGradient(
        w * 0.2,
        h * 0.78,
        10,
        w * 0.2,
        h * 0.78,
        Math.max(w, h) * 0.45,
      );
      g2.addColorStop(0, "rgba(52, 211, 153, 0.07)");
      g2.addColorStop(1, "rgba(8, 10, 15, 0)");
      ctx.fillStyle = g2;
      ctx.fillRect(0, 0, w, h);

      // Subtle optical horizon scan beam
      if (!mq.matches) {
        const beamY = ((t * 42) % (h + 160)) - 80;
        const beamGrad = ctx.createLinearGradient(0, beamY - 40, 0, beamY + 40);
        beamGrad.addColorStop(0, "rgba(54, 214, 231, 0)");
        beamGrad.addColorStop(0.5, "rgba(54, 214, 231, 0.035)");
        beamGrad.addColorStop(1, "rgba(54, 214, 231, 0)");
        ctx.fillStyle = beamGrad;
        ctx.fillRect(0, beamY - 40, w, 80);
      }
    };

    drawFrame();

    const loop = () => {
      if (!mq.matches && isVisible) {
        t += 0.016;
        drawFrame();
      }
      animId = requestAnimationFrame(loop);
    };

    if (!mq.matches) {
      animId = requestAnimationFrame(loop);
    }

    return () => {
      cancelAnimationFrame(animId);
      observer.disconnect();
      window.removeEventListener("resize", resize);
    };
  }, []);

  return (
    <canvas
      ref={canvasRef}
      aria-hidden="true"
      className="pointer-events-none absolute inset-0 h-full w-full"
    />
  );
}
