import { trData } from "./i18n.js";

/**
 * Traduz, assim que chegam da API, os textos fixos que o servidor manda em inglês: sugestões, descrições
 * dos agentes, skills e modos, catálogo de aplicações e a base de conhecimento padrão. Bases criadas pelo
 * usuário, mensagens e nomes de produto passam intactos. Detalhes técnicos do agente (prompt, tools,
 * subagents) ficam em inglês: mostram o que o modelo recebe.
 */

const pairs = (list) => (list ?? []).map((item) => (Array.isArray(item) ? item.map(trData) : item));

export const localizeState = (state) => (state?.suggestions ? { ...state, suggestions: pairs(state.suggestions) } : state);

export const localizeApplications = (items) =>
  Array.isArray(items) ? items.map((item) => ({ ...item, summary: trData(item.summary), description: trData(item.description) })) : items;

const agent = (item) => ({ ...item, description: trData(item.description) });

export const localizeAgents = (data) => (data?.agents ? { ...data, agents: data.agents.map(agent) } : data);

export function localizeAgent(detail) {
  if (!detail) return detail;
  return {
    ...agent(detail),
    skills: (detail.skills ?? []).map((skill) => ({ ...skill, title: trData(skill.title), summary: trData(skill.summary) })),
    modes: (detail.modes ?? []).map((mode) => ({ ...mode, label: trData(mode.label), hint: trData(mode.hint) })),
  };
}

function defaultBase(base) {
  return {
    ...base,
    description: trData(base.description),
    coverage: trData(base.coverage),
    about: (base.about ?? []).map(trData),
    topics: (base.topics ?? []).map((topic) => ({ ...topic, title: trData(topic.title), text: trData(topic.text) })),
    // as perguntas de exemplo ficam como estão: estão no idioma dos catálogos e vão para o chat
    questions: (base.questions ?? []).map((group) => ({ ...group, title: trData(group.title) })),
    tips: (base.tips ?? []).map(trData),
    documents: (base.documents ?? []).map(trData),
  };
}

export const localizeBases = (data) =>
  data?.bases ? { ...data, bases: data.bases.map((base) => (base.readonly ? defaultBase(base) : base)) } : data;
