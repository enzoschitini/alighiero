/** Modos do agente em uso (ex.: pesquisa profunda) e quais o usuário ligou para a próxima mensagem.
 *  Valem para um pedido só: `take()` entrega os ligados e os desliga. `load` recebe o `ApiClient`. */
export class TurnModes {
  constructor(api, agentId) {
    Object.assign(this, { api, agentId });
    this.modes = [];
    this.on = new Set();
  }

  async load() {
    const id = this.agentId();
    this.modes = id ? (await this.api.agent(id)).modes ?? [] : [];
    for (const mode of [...this.on]) if (!this.modes.some((item) => item.id === mode)) this.on.delete(mode);
  }

  list() {
    return this.modes;
  }

  chosen() {
    return this.modes.filter((mode) => this.on.has(mode.id));
  }

  isOn(id) {
    return this.on.has(id);
  }

  toggle(id) {
    if (this.on.has(id)) this.on.delete(id);
    else this.on.add(id);
  }

  /** Desliga todos: o modo ligado vale para o agente em que foi escolhido. */
  clear() {
    this.on.clear();
  }

  take() {
    const ids = [...this.on];
    this.on.clear();
    return ids;
  }
}
