import { tr } from "../../js/core/i18n.js";
import { logger } from "../../js/core/log.js";

const log = logger("content:state");
const KEY = "deep_agents.apps.content";
const MAX_MESSAGES = 30;

/** Canais de mentira. `limit` é o teto de caracteres (ou o recomendado), `tags` quantas hashtags entram. */
export const PLATFORMS = [
  { id: "instagram", name: tr("Instagram caption"), short: "Instagram", limit: 2200, tags: 6, color: "#c13584", hint: tr("Hook, bullets and hashtags") },
  { id: "linkedin", name: tr("LinkedIn post"), short: "LinkedIn", limit: 3000, tags: 3, color: "#0a66c2", hint: tr("Short lines, one idea") },
  { id: "x", name: tr("X post or thread"), short: "X", limit: 280, tags: 2, color: "#5b6770", hint: tr("280 characters per post") },
  { id: "facebook", name: tr("Facebook post"), short: "Facebook", limit: 1000, tags: 2, color: "#1877f2", hint: tr("Conversational and warm") },
  { id: "reels", name: tr("Reels / TikTok script"), short: "Reels", limit: 900, tags: 4, color: "#ff3b5c", hint: tr("Hook, scenes and a closing line") },
  { id: "blog", name: tr("Blog intro"), short: "Blog", limit: 1500, tags: 0, color: "#d97757", hint: tr("Title and opening paragraphs") },
  { id: "email", name: tr("Email newsletter"), short: tr("Email"), limit: 1800, tags: 0, color: "#7c8f6a", hint: tr("Subject, preview and body") },
  { id: "ad", name: tr("Ad copy"), short: tr("Ad"), limit: 120, tags: 0, color: "#c9a14a", hint: tr("Headline, description, button") },
];

export const TONES = [
  { id: "friendly", name: tr("Friendly"), hint: tr("Warm and close") },
  { id: "professional", name: tr("Professional"), hint: tr("Clear and credible") },
  { id: "playful", name: tr("Playful"), hint: tr("Light and fun") },
  { id: "bold", name: tr("Bold"), hint: tr("Direct and punchy") },
  { id: "inspiring", name: tr("Inspiring"), hint: tr("Motivating") },
  { id: "informative", name: tr("Informative"), hint: tr("Useful and plain") },
];

export const LANGUAGES = [["en", "English", "EN"], ["pt", "Português", "PT"], ["es", "Español", "ES"]];

/** Quantos pontos de apoio entram no texto. */
export const LENGTHS = { short: { label: tr("Short"), points: 1 }, medium: { label: tr("Medium"), points: 3 }, long: { label: tr("Long"), points: 5 } };

/** Modelos de mentira: `speed` escala a duração, `price` é o custo (US$) por mil tokens. */
export const MODELS = [
  { id: "quill-2-pro", name: "Quill 2 Pro", hint: tr("Best voice and the closest reading of your brief. Slower."), speed: 1, price: 0.012 },
  { id: "quill-2-flash", name: "Quill 2 Flash", hint: tr("Fast drafts for exploring angles."), speed: 0.5, price: 0.003 },
  { id: "muse-xl", name: "Muse XL", hint: tr("Looser, more expressive writing."), speed: 0.8, price: 0.008 },
];

export const DEFAULT_SYSTEM_PROMPT = tr("You are a senior social media editor. Turn the brief into copy that fits each channel: open with a strong hook, keep one idea per post, stay true to the brand voice and never invent facts that are not in the sources.");

/** Pontos de partida da tela vazia: preenchem a ideia, os canais e o tom. */
export const STARTERS = [
  { title: tr("Launch a product"), text: tr("Our new app that helps freelancers track their time and get paid faster"), platforms: ["instagram", "linkedin", "x"], tone: "bold" },
  { title: tr("Share a quick tip"), text: tr("A five-minute morning routine that makes remote work less chaotic"), platforms: ["linkedin", "instagram"], tone: "friendly" },
  { title: tr("Announce an event"), text: tr("Our free online workshop on building a personal brand, next Thursday at 6 pm"), platforms: ["facebook", "instagram", "email"], tone: "friendly" },
  { title: tr("Turn a document into posts"), text: tr("The key takeaways from our latest report"), platforms: ["linkedin", "x", "instagram"], tone: "informative", sources: true },
  { title: tr("Behind the scenes"), text: tr("A day behind the scenes at our small design studio"), platforms: ["instagram", "reels"], tone: "playful" },
  { title: tr("Promote an offer"), text: tr("20% off our annual plan until Friday"), platforms: ["email", "ad", "facebook"], tone: "bold" },
];

export const SUGGESTIONS = [
  tr("Why we stopped using long meetings and what happened next"),
  tr("A customer story: how a small bakery doubled its online orders"),
  tr("Three mistakes to avoid when you start a newsletter"),
  tr("Our team just hit 10,000 users, and here is what we learned"),
  tr("A beginner's guide to planning a content calendar"),
  tr("Meet the new feature that saves you an hour a week"),
];

export const defaults = () => ({
  platforms: ["instagram", "linkedin"], tone: "friendly", language: "en", length: "medium", audience: "",
  emoji: true, hashtags: true, cta: true, ctaText: "", brandVoice: "",
  useSources: false, sourceKbs: [], notes: [], urls: [], grounding: "blend", cite: true,
  model: MODELS[0].id, creativity: 0.6, variants: 2, avoid: "", systemPrompt: DEFAULT_SYSTEM_PROMPT,
});

export const platformById = (id) => PLATFORMS.find((item) => item.id === id) ?? PLATFORMS[0];
export const toneById = (id) => TONES.find((item) => item.id === id) ?? TONES[0];
export const modelById = (id) => MODELS.find((item) => item.id === id) ?? MODELS[0];

/** O que o modelo "enxerga" de cada geração: vai junto de cada resposta para o texto poder ser refeito. */
export const BATCH_CONFIG = ["audience", "brandVoice", "avoid", "creativity", "hashtags", "ctaText", "grounding", "cite", "model"];
export const pickBatchConfig = (config) => Object.fromEntries(BATCH_CONFIG.map((key) => [key, config[key]]));

/** Estimativa mostrada antes de gerar: tokens, tempo (s) e custo (US$). */
export function estimate(config, sourceCount = 0) {
  const model = modelById(config.model);
  const perDraft = { short: 110, medium: 220, long: 380 }[config.length] ?? 220;
  const drafts = config.platforms.length * config.variants;
  const tokens = Math.round(drafts * perDraft + sourceCount * 420 + 260);
  const seconds = Math.min(10, Math.max(2, (1.2 + config.platforms.length * 0.7 + config.variants * 0.4 + sourceCount * 0.5) * model.speed));
  return { tokens, seconds, cost: (tokens / 1000) * model.price, drafts };
}

export const money = (value) => (value < 0.01 ? "<$0.01" : `$${value.toFixed(value < 1 ? 3 : 2)}`);

export const uid = (prefix) => `${prefix}-${Math.random().toString(36).slice(2, 9)}`;

/** Conversa e configuração do Content Studio, guardadas só neste navegador (os textos são refeitos a partir das sementes). */
export class DraftStore {
  constructor() {
    this.config = defaults();
    this.messages = [];
    this.restore();
  }

  restore() {
    try {
      const saved = JSON.parse(globalThis.localStorage?.getItem(KEY) ?? "null");
      if (!saved || saved.version !== 1) return;
      this.config = { ...defaults(), ...saved.config };
      if (!MODELS.some((model) => model.id === this.config.model)) this.config.model = MODELS[0].id;
      if (!this.config.platforms?.length) this.config.platforms = defaults().platforms;
      this.messages = (saved.messages ?? []).filter((message) => message && (message.role !== "batch" || message.drafts?.length));
    } catch (error) {
      log.error("draft not restored", error);
    }
  }

  save() {
    try {
      const replacer = (key, value) => (key === "fresh" ? undefined : value);
      globalThis.localStorage?.setItem(KEY, JSON.stringify({ version: 1, config: this.config, messages: this.messages.slice(-MAX_MESSAGES) }, replacer));
    } catch (error) {
      log.error("draft not saved", error);
    }
  }

  add(message) {
    const entry = { id: uid("m"), at: Date.now(), ...message };
    this.messages.push(entry);
    return entry;
  }

  remove(id) {
    this.messages = this.messages.filter((message) => message.id !== id);
  }

  removeDraft(batchId, draftId) {
    const batch = this.messages.find((item) => item.id === batchId);
    if (!batch) return;
    batch.drafts = batch.drafts.filter((draft) => draft.id !== draftId);
    if (!batch.drafts.length) this.remove(batchId);
  }

  clear() {
    this.messages = [];
  }

  resetConfig() {
    const { notes, urls, sourceKbs } = this.config;
    this.config = { ...defaults(), notes, urls, sourceKbs };
  }

  batches() {
    return this.messages.filter((message) => message.role === "batch");
  }
}
