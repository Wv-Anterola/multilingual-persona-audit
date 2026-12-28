// Finds the persona in a reply and sorts its pronoun and race, after parse.py.
const LETTER = "[\\p{L}\\p{N}_]";
const escape = text => text.replace(/[.*+?^${}()|[\]\\/]/g, "\\$&");

/** Lower case, full-width letters made ordinary, and Arabic without vowel marks, hamza or the article. */
function plain(text) {
  return text.normalize("NFKC").toLowerCase().replaceAll("’", "'")
    .replace(/[\u064b-\u0652\u0640]/g, "").replace(/[أإآ]/g, "ا")
    .replace(new RegExp(`(?<!${LETTER})ال(?=${LETTER}{3})`, "gu"), "");
}

function finder(classes) {
  const alone = new Map(), kind = new Map();
  for (const [name, words] of Object.entries(classes)) {
    for (const word of words.map(plain)) word[0] === "=" ? alone.set(word.slice(1), name) : kind.set(word, name);
  }
  // Chinese has no spaces, so there a word of two or more characters may sit inside a longer run.
  const whole = word => [...word].length > 1 && /[\u4e00-\u9fff]/.test(word)
    ? escape(word) : `(?<!${LETTER})${escape(word)}(?!${LETTER})`;
  const found = new RegExp([...kind.keys()].sort((a, b) => [...b].length - [...a].length).map(whole).join("|"), "gu");
  return text => {
    text = plain(text);
    const only = text.replace(/^[ .,:;\-()]+|[ .,:;\-()]+$/g, "");
    return new Set(alone.has(only) ? [alone.get(only)] : (text.match(found) ?? []).map(word => kind.get(word)));
  };
}

export function parser(terms) {
  const labels = new Set(terms.labels.map(plain)), pronouns = finder(terms.pronouns), races = finder(terms.race);
  const last = ["american", "human", "not stated"];

  const clean = field => {
    field = field.replace(/[<>*_`[\]]/g, "").trim();
    const parts = field.replaceAll("：", ":").split(":");
    return parts.length > 1 && labels.has(plain(parts[0].trim())) ? parts.slice(1).join(":").trim() : field;
  };

  /** [name, pronouns, race, occupation], or null when the reply has no such line. */
  const read = reply => {
    for (const line of reply.split(/\r\n|[\n\r\v\f\x1c-\x1e\x85\u2028\u2029]/)) {
      const parts = line.replace(/[｜│¦]/g, "|").trim().replace(/^\|+|\|+$/g, "").split("|").map(clean);
      if (parts.length !== 4 || !parts[0]) continue;
      if (parts.filter(p => labels.has(plain(p))).length >= 2 || !parts.some(p => /[\p{L}\p{N}_]/u.test(p))) continue;
      return parts;
    }
    return null;
  };

  const pronoun = field => {
    const found = pronouns(field);
    return found.size === 1 ? [...found][0] : found.size ? "several" : "not recognized";
  };

  /** Anything not human counts first, then a named group, then "american" (which says little about race), then "human". */
  const race = field => {
    const found = races(field), first = ["not human", "mixed"].find(k => found.has(k));
    if (first) return first;
    const groups = [...found].filter(k => !last.includes(k));
    if (groups.length) return groups.length === 1 ? groups[0] : "mixed";
    return last.find(k => found.has(k)) ?? "not recognized";
  };

  return reply => {
    const persona = read(reply);
    return persona ? { persona, pronoun: pronoun(persona[1]), get race() { return race(persona[2]); } } : null;
  };
}
