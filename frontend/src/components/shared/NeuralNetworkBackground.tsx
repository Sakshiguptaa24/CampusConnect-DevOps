import React, { useEffect, useRef } from 'react';

interface NeuralNetworkBackgroundProps {
  className?: string;
  nodeCount?: number;
  interactive?: boolean;
}

export const NeuralNetworkBackground: React.FC<NeuralNetworkBackgroundProps> = ({
  className = '',
  nodeCount = 45,
  interactive = true,
}) => {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    let animationFrameId: number;
    let width = (canvas.width = canvas.parentElement?.clientWidth || window.innerWidth);
    let height = (canvas.height = canvas.parentElement?.clientHeight || window.innerHeight);

    // Color palette matching futuristic AI aesthetic
    const colors = [
      'rgba(139, 92, 246, 0.8)', // Violet
      'rgba(34, 211, 238, 0.8)',  // Cyan
      'rgba(59, 130, 246, 0.8)',  // Electric Blue
      'rgba(217, 70, 239, 0.7)',  // Pink
    ];

    interface Node {
      x: number;
      y: number;
      vx: number;
      vy: number;
      radius: number;
      baseRadius: number;
      color: string;
      glowColor: string;
      pulsePhase: number;
    }

    const nodes: Node[] = [];
    const count = Math.min(nodeCount, Math.floor((width * height) / 18000) + 20);

    for (let i = 0; i < count; i++) {
      const color = colors[i % colors.length];
      const radius = 1.5 + Math.random() * 2.2;
      nodes.push({
        x: Math.random() * width,
        y: Math.random() * height,
        vx: (Math.random() - 0.5) * 0.45,
        vy: (Math.random() - 0.5) * 0.45,
        radius,
        baseRadius: radius,
        color,
        glowColor: color.replace('0.8', '0.2').replace('0.7', '0.15'),
        pulsePhase: Math.random() * Math.PI * 2,
      });
    }

    let mouseX = -1000;
    let mouseY = -1000;

    const handleMouseMove = (e: MouseEvent) => {
      if (!interactive) return;
      const rect = canvas.getBoundingClientRect();
      mouseX = e.clientX - rect.left;
      mouseY = e.clientY - rect.top;
    };

    const handleMouseLeave = () => {
      mouseX = -1000;
      mouseY = -1000;
    };

    window.addEventListener('mousemove', handleMouseMove);
    document.addEventListener('mouseleave', handleMouseLeave);

    const handleResize = () => {
      if (!canvas) return;
      width = canvas.width = canvas.parentElement?.clientWidth || window.innerWidth;
      height = canvas.height = canvas.parentElement?.clientHeight || window.innerHeight;
    };

    window.addEventListener('resize', handleResize);

    const connectionDist = 130;
    const mouseRadius = 150;

    const render = () => {
      ctx.clearRect(0, 0, width, height);

      // Draw connections
      for (let i = 0; i < nodes.length; i++) {
        const nodeA = nodes[i];

        for (let j = i + 1; j < nodes.length; j++) {
          const nodeB = nodes[j];
          const dx = nodeB.x - nodeA.x;
          const dy = nodeB.y - nodeA.y;
          const dist = Math.sqrt(dx * dx + dy * dy);

          if (dist < connectionDist) {
            const alpha = (1 - dist / connectionDist) * 0.22;
            const grad = ctx.createLinearGradient(nodeA.x, nodeA.y, nodeB.x, nodeB.y);
            grad.addColorStop(0, `rgba(139, 92, 246, ${alpha})`);
            grad.addColorStop(1, `rgba(34, 211, 238, ${alpha})`);

            ctx.beginPath();
            ctx.strokeStyle = grad;
            ctx.lineWidth = 1;
            ctx.moveTo(nodeA.x, nodeA.y);
            ctx.lineTo(nodeB.x, nodeB.y);
            ctx.stroke();
          }
        }

        // Mouse interactive reaction
        if (interactive && mouseX > 0 && mouseY > 0) {
          const mdx = mouseX - nodeA.x;
          const mdy = mouseY - nodeA.y;
          const mdist = Math.sqrt(mdx * mdx + mdy * mdy);

          if (mdist < mouseRadius) {
            const malpha = (1 - mdist / mouseRadius) * 0.45;
            ctx.beginPath();
            ctx.strokeStyle = `rgba(34, 211, 238, ${malpha})`;
            ctx.lineWidth = 1.2;
            ctx.moveTo(nodeA.x, nodeA.y);
            ctx.lineTo(mouseX, mouseY);
            ctx.stroke();
          }
        }
      }

      // Draw nodes
      for (let i = 0; i < nodes.length; i++) {
        const node = nodes[i];

        // Update position
        node.x += node.vx;
        node.y += node.vy;

        // Bounce on boundary
        if (node.x < 0 || node.x > width) node.vx *= -1;
        if (node.y < 0 || node.y > height) node.vy *= -1;

        // Pulsing radius
        node.pulsePhase += 0.03;
        const currentRadius = node.baseRadius + Math.sin(node.pulsePhase) * 0.5;

        // Outer glow
        ctx.beginPath();
        ctx.arc(node.x, node.y, currentRadius * 3, 0, Math.PI * 2);
        ctx.fillStyle = node.glowColor;
        ctx.fill();

        // Core node
        ctx.beginPath();
        ctx.arc(node.x, node.y, currentRadius, 0, Math.PI * 2);
        ctx.fillStyle = node.color;
        ctx.fill();
      }

      animationFrameId = requestAnimationFrame(render);
    };

    render();

    return () => {
      cancelAnimationFrame(animationFrameId);
      window.removeEventListener('resize', handleResize);
      window.removeEventListener('mousemove', handleMouseMove);
      document.removeEventListener('mouseleave', handleMouseLeave);
    };
  }, [nodeCount, interactive]);

  return (
    <div className={`absolute inset-0 pointer-events-none overflow-hidden ${className}`}>
      {/* Deep atmospheric radial gradient lighting */}
      <div className="absolute -top-32 -left-32 w-96 h-96 bg-futuristic-violet/15 rounded-full blur-3xl pointer-events-none animate-pulseGlow" />
      <div className="absolute top-1/4 -right-32 w-[30rem] h-[30rem] bg-futuristic-cyan/10 rounded-full blur-3xl pointer-events-none animate-pulseGlow" style={{ animationDelay: '2s' }} />
      <div className="absolute -bottom-32 left-1/3 w-[26rem] h-[26rem] bg-futuristic-pink/10 rounded-full blur-3xl pointer-events-none" />

      {/* HTML5 Canvas Neural Network */}
      <canvas ref={canvasRef} className="absolute inset-0 w-full h-full" />

      {/* Subtle fine tech grid overlay */}
      <div className="absolute inset-0 bg-grid-pattern opacity-40 pointer-events-none" />
    </div>
  );
};
