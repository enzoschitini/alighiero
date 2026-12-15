/**
 * Nome de um modelo para mostrar às pessoas: "anthropic:claude-sonnet-5-5" vira "Claude Sonnet 5.5".
 * O id continua sendo o que vai ao servidor; isto só muda o texto na tela.
 *
 * Teste (sem custo): em um console do navegador, `modelName("openai:gpt-5.4-mini")` → "GPT 5.4 Mini".
 */

const ACRONYMS = { gpt: "GPT", llm: "LLM", oss: "OSS" };
const PROVIDERS = { openai: "OpenAI", anthropic: "Anthropic", google: "Google", groq: "Groq", mistral: "Mistral", xai: "xAI" };

const isDate = (part) => /^\d{6,}$/.test(part);
const isVersionPart = (part) => /^\d{1,2}$/.test(part);
const capitalize = (word) => (/^[a-z]/.test(word) && !/\d/.test(word) ? word[0].toUpperCase() + word.slice(1) : word);

export function providerName(provider) {
  const key = String(provider || "").trim().toLowerCase();
  return PROVIDERS[key] ?? (key ? key[0].toUpperCase() + key.slice(1) : "");
}

export function modelName(spec) {
  const id = String(spec || "").replace(/^[^:]+:/, "").trim();
  if (!id) return "…";
  const words = [];
  for (const part of id.split(/[-_\s]+/).filter((item) => item && !isDate(item))) {
    const last = words.length - 1;
    // "5" "5" vira "5.5"; "6.1" e "4o" ficam como estão
    if (last >= 0 && isVersionPart(part) && /^\d+(\.\d+)*$/.test(words[last]) && isVersionPart(words[last].split(".").at(-1))) words[last] += `.${part}`;
    else words.push(part);
  }
  return words.map((word) => ACRONYMS[word.toLowerCase()] ?? capitalize(word)).join(" ");
}
