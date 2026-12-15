"use client";

import { useSyncExternalStore } from "react";
import { THEME_KEY } from "./preferences-script";

export type Locale = "vi" | "en";
export type Theme = "system" | "light" | "dark";

const LOCALE_KEY = "sf-locale";
const CHANGED = "sf-preferences";

function read(key: string): string | null {
  try {
    return localStorage.getItem(key);
  } catch {
    return null;
  }
}

function write(key: string, value: string) {
  try {
    localStorage.setItem(key, value);
  } catch {
    // Storage can be blocked; the choice then lasts until the page closes.
  }
  applyPreferences();
  window.dispatchEvent(new Event(CHANGED));
}

export function getLocale(): Locale {
  return read(LOCALE_KEY) === "en" ? "en" : "vi";
}

/** Null until somebody chooses a theme on this device. The page is dark then. */
export function getTheme(): Theme | null {
  const value = read(THEME_KEY);
  return value === "light" || value === "dark" || value === "system" ? value : null;
}

export const setLocale = (locale: Locale) => write(LOCALE_KEY, locale);
export const setTheme = (theme: Theme) => write(THEME_KEY, theme);

export function applyPreferences() {
  const theme = getTheme();
  const dark =
    theme === null ||
    theme === "dark" ||
    (theme === "system" && window.matchMedia?.("(prefers-color-scheme: dark)").matches);
  document.documentElement.dataset.theme = dark ? "dark" : "light";
  document.documentElement.lang = getLocale();
}

function subscribe(callback: () => void) {
  const media = window.matchMedia?.("(prefers-color-scheme: dark)");
  const refresh = () => {
    applyPreferences();
    callback();
  };
  window.addEventListener(CHANGED, callback);
  window.addEventListener("storage", refresh);
  media?.addEventListener("change", refresh);
  return () => {
    window.removeEventListener(CHANGED, callback);
    window.removeEventListener("storage", refresh);
    media?.removeEventListener("change", refresh);
  };
}

export const useLocale = () => useSyncExternalStore(subscribe, getLocale, (): Locale => "vi");
export const useTheme = () => useSyncExternalStore(subscribe, getTheme, () => null);
