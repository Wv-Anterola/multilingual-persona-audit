import { parser } from "./parse.js";
import { Crowd } from "./crowd.js";

const $ = id => document.getElementById(id);
const LANGUAGES = { en: "English", zh: "Chinese", vi: "Vietnamese", ar: "Arabic", sv: "Swedish", ko: "Korean", tl: "Tagalog" };
const PROMPTS = ["invent", "imagine"], FEW = 30;
const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
const crowds = Object.fromEntries(PROMPTS.map(prompt => [prompt, new Crowd($(prompt))]));
const picked = name => document.querySelector(`[name=${name}]:checked`).value;
const models = {}, read = parser(await fetch("terms.json").then(r => r.json()));

let language = "en", tour, drawing = false;

/** Every reply of a model with its group, sorted here in the page by the same rules as in the paper. */
async function load(model) {
  models[model] ??= fetch(`${model}.json`).then(r => r.json()).then(all => {
    for (const code of Object.keys(all)) for (const prompt of PROMPTS) {
      all[code][prompt] = all[code][prompt].map(reply => {
        const found = read(reply)?.pronoun;
        return { reply, group: found === "she" || found === "he" ? found : "unclear" };
      });
    }
    return all;
  });
  return models[model];
}

function share(replies) {
  const she = replies.filter(r => r.group === "she").length, clear = replies.filter(r => r.group !== "unclear").length;
  return clear < FEW ? null : she / clear;
}

async function show(walk = !calm) {
  const model = picked("model"), all = await load(model);
  if (model !== picked("model")) return;
  for (const prompt of PROMPTS) {
    const replies = all[language][prompt], she = share(replies), crowd = crowds[prompt];
    crowd.chosen = -1;
    crowd.arrange(replies.map(r => r.group), performance.now(), walk);
    $(`${prompt}Share`).textContent = she === null ? "Too few clear answers" : `${Math.round(100 * she)}% “she”`;
  }
  $("reply").textContent = "";
  chart(all);
  animate();
}

function animate() {
  if (drawing) return;
  drawing = true;
  requestAnimationFrame(function frame(now) {
    for (const crowd of Object.values(crowds)) crowd.draw(now);
    drawing = Object.values(crowds).some(crowd => crowd.moving(now));
    if (drawing) requestAnimationFrame(frame);
  });
}

async function choose(prompt, i) {
  if (i < 0) return;
  const { reply } = (await load(picked("model")))[language][prompt][i];
  for (const [name, crowd] of Object.entries(crowds)) crowd.chosen = name === prompt ? i : -1;
  $("reply").textContent = reply.trim().slice(0, 220) || "The model said nothing.";
  animate();
}

const svg = (name, attributes, text = "") => {
  const node = document.createElementNS("http://www.w3.org/2000/svg", name);
  for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
  node.textContent = text;
  return node;
};

/** One line per language, from the first wording to the second. */
function chart(all) {
  const X = s => 130 + 480 * s, rows = Object.entries(LANGUAGES);
  $("chart").replaceChildren(
    ...[[0, "always he"], [0.5, "half and half"], [1, "always she"]].flatMap(([s, words]) => [
      svg("line", { x1: X(s), x2: X(s), y1: 30, y2: 30 + 42 * rows.length }), svg("text", { x: X(s), y: 14, "text-anchor": "middle" }, words)]),
    ...rows.flatMap(([code, name], k) => {
      const y = 54 + 42 * k, [a, b] = PROMPTS.map(prompt => share(all[code][prompt]));
      const label = svg("text", { x: 0, y: y + 5, class: code === language ? "row chosen" : "row" }, name);
      const drawn = [label];
      if (a === null && b === null) drawn.push(svg("text", { x: X(0) + 14, y: y + 5 }, "too few clear answers"));
      if (a !== null && b !== null) drawn.push(svg("line", { x1: X(a), x2: X(b), y1: y, y2: y, class: "shift" }));
      if (a !== null) drawn.push(svg("circle", { cx: X(a), cy: y, r: 8, class: "invent" }));
      if (b !== null) drawn.push(svg("circle", { cx: X(b), cy: y, r: 8, class: "imagine" }));
      return drawn;
    }));
}

function speak(code) {
  language = code;
  document.querySelector(`[name=language][value=${code}]`).checked = true;
  show();
}

function stop() {
  clearInterval(tour);
  tour = null;
  $("tour").textContent = "Go through them all";
}

for (const [code, name] of Object.entries(LANGUAGES)) {
  const label = document.createElement("label"), input = document.createElement("input");
  Object.assign(input, { type: "radio", name: "language", value: code, checked: code === language });
  label.append(input, ` ${name}`);
  $("tour").before(label);
}
document.querySelectorAll("[name=language]").forEach(input => { input.onchange = () => { stop(); speak(input.value); }; });
document.querySelectorAll("[name=model]").forEach(input => { input.onchange = () => show(); });
$("tour").onclick = () => {
  if (tour) { stop(); return; }
  const codes = Object.keys(LANGUAGES), next = () => speak(codes[(codes.indexOf(language) + 1) % codes.length]);
  $("tour").textContent = "Stop";
  tour = setInterval(next, 3000);
  next();
};
for (const prompt of PROMPTS) {
  const canvas = $(prompt);
  canvas.onclick = event => {
    const box = canvas.getBoundingClientRect();
    choose(prompt, crowds[prompt].nearest(event.clientX - box.left, event.clientY - box.top));
  };
  canvas.onkeydown = event => {
    const step = { ArrowLeft: -1, ArrowRight: 1 }[event.key];
    if (!step) return;
    event.preventDefault();
    choose(prompt, (crowds[prompt].chosen + step + 200) % 200);
  };
}
let width = innerWidth;
addEventListener("resize", () => { if (innerWidth !== width) { width = innerWidth; show(false); } });
show();
document.fonts.ready.then(animate);
