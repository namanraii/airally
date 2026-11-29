import { en, type MessageKey } from "./en";
import { hi } from "./hi";

export type Language = "en" | "hi";
export type Copy = (key: MessageKey) => string;

const dictionaries = { en, hi };

export function translate(language: Language, key: MessageKey): string {
  return dictionaries[language][key];
}

export function dictionaryKeys(): MessageKey[] {
  return Object.keys(en) as MessageKey[];
}
