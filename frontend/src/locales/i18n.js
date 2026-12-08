import en from "./en";
import ta from "./ta";

const DICTIONARIES = { en, ta };

export function translate(lang, path, fallback = "") {
  const dict = DICTIONARIES[lang] || DICTIONARIES.en;
  const parts = path.split(".");
  let cur = dict;
  for (const p of parts) {
    if (cur && Object.prototype.hasOwnProperty.call(cur, p)) {
      cur = cur[p];
    } else {
      cur = null;
      break;
    }
  }
  if (typeof cur === "string") return cur;
  // Fallback to English
  let enCur = DICTIONARIES.en;
  for (const p of parts) {
    enCur = enCur && enCur[p];
  }
  return typeof enCur === "string" ? enCur : fallback || path;
}
