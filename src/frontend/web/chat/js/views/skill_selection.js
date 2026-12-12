const KEY = "disabledSkills";

/** Skills do agente em uso e quais o usuário desligou; a escolha fica no navegador. `load` recebe o `ApiClient`. */
export class SkillSelection {
  constructor(prefs, api, agentId) {
    Object.assign(this, { prefs, api, agentId });
    this.skills = [];
  }

  async load() {
    const id = this.agentId();
    this.skills = id ? (await this.api.agent(id)).skills ?? [] : [];
  }

  list() {
    return this.skills;
  }

  disabled() {
    const saved = this.prefs.get(KEY, []);
    return Array.isArray(saved) ? saved : [];
  }

  isOn(name) {
    return !this.disabled().includes(name);
  }

  toggle(name) {
    const off = this.disabled();
    this.prefs.set(KEY, off.includes(name) ? off.filter((item) => item !== name) : [...off, name]);
  }
}
