"use client";

import { useCallback } from "react";
import { type Locale, useLocale } from "@/lib/preferences";
import { en } from "./en";
import { type MessageKey, vi } from "./vi";

const dictionaries: Record<Locale, Record<MessageKey, string>> = { vi, en };

export type Params = Record<string, string | number>;

export function translate(locale: Locale, key: MessageKey, params: Params = {}): string {
  return dictionaries[locale][key].replace(/\{(\w+)\}/g, (match, name: string) =>
    name in params ? String(params[name]) : match,
  );
}

export function useT() {
  const locale = useLocale();
  return useCallback(
    (key: MessageKey, params?: Params) => translate(locale, key, params),
    [locale],
  );
}

export function useDate() {
  const locale = useLocale();
  return (value: string) => new Date(value).toLocaleDateString(locale);
}

export type Translate = ReturnType<typeof useT>;
export type { MessageKey };
