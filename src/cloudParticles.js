// Cloud particle system — reacts to hand presence in real time.
// Particles form a cloud shape and scatter when a hand gets close,
// then spring back to their home positions using simple physics.

const PARTICLE_COUNT = 700;
const REPEL_RADIUS = 130;   // px — how far a hand pushes particles
const REPEL_FORCE  = 12;    // push strength
const SPRING       = 0.042; // how fast particles return home
const FRICTION     = 0.80;  // velocity damping per frame

// Cloud shape: overlapping blobs in normalized (0-1) screen space.
// cx/cy = center, r = radius in normalized units.
const CLOUD_BLOBS = [
    { cx: 0.50, cy: 0.42, r: 0.11 }, // main body
    { cx: 0.40, cy: 0.46, r: 0.08 }, // left wing
    { cx: 0.60, cy: 0.46, r: 0.08 }, // right wing
    { cx: 0.45, cy: 0.35, r: 0.07 }, // top-left puff
    { cx: 0.55, cy: 0.35, r: 0.07 }, // top-right puff
    { cx: 0.50, cy: 0.31, r: 0.05 }, // top peak
];

function sampleHomePoint(W, H) {
    const b = CLOUD_BLOBS[Math.floor(Math.random() * CLOUD_BLOBS.length)];
    const angle = Math.random() * Math.PI * 2;
    // sqrt for uniform distribution inside the circle
    const dist  = Math.sqrt(Math.random()) * b.r;
    return {
        x: (b.cx + Math.cos(angle) * dist) * W,
        y: (b.cy + Math.sin(angle) * dist) * H,
    };
}

class Particle {
    constructor(W, H) {
        const home = sampleHomePoint(W, H);
        this.homeX = home.x;
        this.homeY = home.y;
        // Start from a random position so they "fly in" on load
        this.x  = Math.random() * W;
        this.y  = Math.random() * H;
        this.vx = (Math.random() - 0.5) * 4;
        this.vy = (Math.random() - 0.5) * 4;
        this.r         = 1.8 + Math.random() * 4.2;
        this.baseAlpha = 0.35 + Math.random() * 0.65;
    }

    update(handPts, W, H) {
        // Spring force: pull back to home position
        this.vx += (this.homeX - this.x) * SPRING;
        this.vy += (this.homeY - this.y) * SPRING;

        // Repulsion from every hand landmark
        for (const pt of handPts) {
            const px = pt.x * W;
            const py = pt.y * H;
            const dx = this.x - px;
            const dy = this.y - py;
            const d2 = dx * dx + dy * dy;
            if (d2 < REPEL_RADIUS * REPEL_RADIUS) {
                const d = Math.sqrt(d2) || 1;
                const f = ((REPEL_RADIUS - d) / REPEL_RADIUS) * REPEL_FORCE;
                this.vx += (dx / d) * f;
                this.vy += (dy / d) * f;
            }
        }

        this.vx *= FRICTION;
        this.vy *= FRICTION;
        this.x  += this.vx;
        this.y  += this.vy;
    }

    draw(ctx) {
        // Particles moving fast look more transparent (scattered feel)
        const speed = Math.hypot(this.vx, this.vy);
        const alpha = Math.max(0.04, this.baseAlpha - speed * 0.025);
        ctx.globalAlpha = alpha;
        ctx.beginPath();
        ctx.arc(this.x, this.y, this.r, 0, Math.PI * 2);
        ctx.fill();
    }
}

export class CloudParticleSystem {
    constructor() {
        this.canvas    = null;
        this.ctx       = null;
        this.particles = [];
        this.W = 0;
        this.H = 0;
    }

    init(W, H) {
        this.canvas = document.createElement('canvas');
        this.canvas.style.cssText = [
            'position:absolute',
            'left:0',
            'top:0',
            'pointer-events:none',
            'width:100vw',
            'height:100vh',
        ].join(';');

        // Insert before output_canvas so hand landmarks stay on top
        const outputCanvas = document.getElementById('output_canvas');
        document.body.insertBefore(this.canvas, outputCanvas);

        this.ctx = this.canvas.getContext('2d');
        this._rebuild(W, H);
    }

    resize(W, H) {
        if (W === this.W && H === this.H) return;
        this._rebuild(W, H);
    }

    _rebuild(W, H) {
        this.W = W;
        this.H = H;
        this.canvas.width  = W;
        this.canvas.height = H;
        this.particles = Array.from(
            { length: PARTICLE_COUNT },
            () => new Particle(W, H)
        );
    }

    // handResults = handState.results from handDetection.js
    update(handResults) {
        const pts = [];
        if (handResults?.landmarks) {
            for (const hand of handResults.landmarks) {
                for (const lm of hand) pts.push(lm);
            }
        }
        for (const p of this.particles) p.update(pts, this.W, this.H);
    }

    draw() {
        const { ctx, W, H } = this;
        ctx.clearRect(0, 0, W, H);

        // Soft glow to make particles look fluffy
        ctx.shadowBlur  = 10;
        ctx.shadowColor = 'rgba(210, 230, 255, 0.5)';
        ctx.fillStyle   = 'rgb(235, 245, 255)';

        for (const p of this.particles) p.draw(ctx);

        // Reset canvas state
        ctx.globalAlpha = 1;
        ctx.shadowBlur  = 0;
    }
}
