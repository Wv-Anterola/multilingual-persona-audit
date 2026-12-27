// 200 people on a canvas, one for each reply, who walk to "she", "he" or neither.
const COLORS = { she: [212, 84, 26], unclear: [178, 189, 206], he: [30, 81, 183] };
const INK = "#14233f", GOLDEN = Math.PI * (3 - Math.sqrt(5)), WALK = 1100;
const ease = x => (x < 0.5 ? 4 * x ** 3 : 1 - (2 - 2 * x) ** 3 / 2);

export class Crowd {
  constructor(canvas) {
    this.canvas = canvas;
    this.people = Array.from({ length: 200 }, () => ({ x: 0, y: 0, color: COLORS.unclear }));
    this.started = -Infinity;
    this.chosen = -1;
  }

  layout() {
    const width = Math.max(this.canvas.clientWidth, 100), ratio = Math.min(devicePixelRatio || 1, 2);
    this.space = (width - 24) / 50; // three equal groups are the widest the crowd can get
    this.width = width; this.height = Math.round(29 * this.space + 44); this.ratio = ratio;
    this.canvas.width = width * ratio; this.canvas.height = this.height * ratio;
    this.canvas.style.height = `${this.height}px`;
  }

  /** Sends everyone to a group: `groups` holds "she", "he" or "unclear" for each person. */
  arrange(groups, now, walk = true) {
    this.layout();
    const { space, width, height } = this, middle = (height - 34) / 2;
    const names = ["she", "unclear", "he"].filter(name => groups.includes(name));
    const count = name => groups.filter(g => g === name).length;
    const half = names.map(name => Math.max(space * Math.sqrt(count(name)) + space * 0.7, 34));
    const spare = (width - 2 * half.reduce((a, b) => a + b, 0)) / (names.length + 1);
    this.labels = [];
    let x = 0;
    names.forEach((name, k) => {
      x += spare + half[k];
      this.labels.push({ x, words: `${count(name)} ${name}` });
      let n = 0;
      this.people.forEach((person, i) => {
        if (groups[i] !== name) return;
        const r = space * Math.sqrt(n + 0.5), a = n++ * GOLDEN;
        Object.assign(person, {
          from: this.placed ? [person.x, person.y] : [width / 2 + space * Math.sqrt(i + 0.5) * Math.cos(i * GOLDEN), middle + space * Math.sqrt(i + 0.5) * Math.sin(i * GOLDEN)],
          to: [x + r * Math.cos(a), middle + r * Math.sin(a)], before: person.color, after: COLORS[name], wait: (i * 0.618 % 1) * 350,
        });
      });
      x += half[k];
    });
    this.placed = true;
    this.started = walk ? now : -Infinity;
  }

  moving(now) { return now - this.started < WALK + 400; }

  draw(now) {
    if (!this.placed) return;
    const g = this.canvas.getContext("2d"), { space } = this;
    g.setTransform(this.ratio, 0, 0, this.ratio, 0, 0);
    g.clearRect(0, 0, this.width, this.height);
    for (const person of this.people) {
      const part = Math.min(Math.max((now - this.started - person.wait) / WALK, 0), 1), p = ease(part);
      const far = Math.hypot(person.to[0] - person.from[0], person.to[1] - person.from[1]);
      person.x = person.from[0] + p * (person.to[0] - person.from[0]);
      person.y = person.from[1] + p * (person.to[1] - person.from[1]);
      person.color = person.after.map((c, k) => person.before[k] + p * (c - person.before[k]));
      person.hop = part > 0 && part < 1 ? Math.abs(Math.sin(p * far / space)) * space * 0.25 : 0;
    }
    [...this.people].sort((a, b) => a.y - b.y).forEach(person => this.figure(g, person));
    if (this.chosen >= 0) {
      const { x, y } = this.people[this.chosen];
      g.beginPath(); g.arc(x, y, space * 1.35, 0, 2 * Math.PI);
      g.strokeStyle = INK; g.lineWidth = 2; g.stroke();
    }
    g.font = `700 ${this.width < 400 ? 15 : 17}px "Atkinson Hyperlegible", Verdana, sans-serif`;
    g.textAlign = "center"; g.textBaseline = "middle"; g.fillStyle = INK;
    for (const { x, words } of this.labels) g.fillText(words, x, this.height - 14);
  }

  figure(g, { x, y, color, hop }) {
    const s = this.space * 0.82, top = y - hop;
    g.fillStyle = `rgb(${color.map(Math.round)})`;
    g.strokeStyle = "#fff"; g.lineWidth = s * 0.16;
    g.beginPath();
    g.moveTo(x - s * 0.62, top + s * 0.95);
    g.bezierCurveTo(x - s * 0.62, top - s * 0.25, x + s * 0.62, top - s * 0.25, x + s * 0.62, top + s * 0.95);
    g.closePath(); g.stroke(); g.fill();
    g.beginPath(); g.arc(x, top - s * 0.5, s * 0.42, 0, 2 * Math.PI);
    g.stroke(); g.fill();
  }

  /** The person under a point, if anyone is close enough. */
  nearest(x, y) {
    const away = this.people.map(p => Math.hypot(p.x - x, p.y - y)), least = Math.min(...away);
    return least < Math.max(this.space * 1.5, 14) ? away.indexOf(least) : -1;
  }
}
