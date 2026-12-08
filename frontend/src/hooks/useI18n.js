import { useCallback } from "react";
import { useSelector } from "react-redux";
import { translate } from "../locales/i18n";

export function useI18n() {
  const language = useSelector((state) => state.ui.language);
  const t = useCallback((path, fallback) => translate(language, path, fallback), [language]);
  return { language, t };
}
