import { tr } from "./core/i18n.js";
import { DEBUG, logger } from "./core/log.js";

const log = logger("turn-controller");
const STOP_RETRIES = 5;
const STOP_RETRY_MS = 300;
const STOP_TIMEOUT_MS = 20000;

/** Un turno alla volta: apre il flusso, passa gli eventi alla risposta e riallinea lo stato con il server. */
export class TurnController {
  constructor({ api, store, conversation, composer, toast, instructions, knowledgeBases, disabledSkills, modes, onSettled }) {
    Object.assign(this, { api, store, conversation, composer, toast, instructions, knowledgeBases, disabledSkills, modes, onSettled });
    this.abort = null;
  }

  send(text, { replaceLast = false } = {}) {
    const message = text.trim();
    if (!message) return false;
    if (this.store.busy) {
      this.toast.show(tr("A response is in progress: wait for it to finish."));
      return false;
    }
    this.run(message, replaceLast).catch((error) => log.error("turn not completed", error));
    return true;
  }

  async run(text, replaceLast) {
    this.store.setBusy(true);
    const turn = this.conversation.startTurn(text, { replaceLast });
    this.composer.setView("chat");
    if (!replaceLast) this.composer.clear();
    this.abort = new AbortController();
    let failure = "";
    try {
      const body = {
        message: text, debug: DEBUG, replace_last: replaceLast, instructions: this.instructions(),
        agent_id: this.store.state.agent || undefined, knowledge_base_ids: this.knowledgeBases(),
        disabled_skills: this.disabledSkills(), modes: this.modes ? this.modes() : [],
      };
      this.composer.renderPicked();
      for await (const event of this.api.chat(body, this.abort.signal)) turn.view.handle(event);
      if (turn.view.outcome === "failed") failure = turn.view.errorMessage;
      else if (!turn.view.outcome) failure = tr("the connection closed before the end");
    } catch (error) {
      failure = error.name === "AbortError" ? tr("the server did not confirm the stop") : error.message;
      log.error("stream interrupted", error);
    }
    this.abort = null;
    await this.settle(turn, text, replaceLast, failure);
  }

  async settle(turn, text, replaceLast, failure) {
    try {
      const outcome = failure ? "failed" : turn.view.outcome;
      if (outcome === "failed") turn.view.fail(failure, replaceLast ? null : () => this.retry(turn, text));
      await this.refresh();
      this.store.setBusy(false);
      if (outcome === "done") {
        this.conversation.markSaved(turn);
        this.onSettled({ redraw: false, files: turn.view.files });
        return;
      } else if (replaceLast) {
        this.onSettled({ redraw: true });
        this.toast.show(failure ? tr("Error: {error}. The previous response was kept.", { error: failure }) : tr("Stopped: the previous response was kept."));
        return;
      } else if (outcome === "discarded") {
        this.onSettled({ redraw: true });
        this.composer.restore(text);
        return;
      }
      this.onSettled({ redraw: false });
    } catch (error) {
      log.error("closing the turn failed", error);
      this.store.setBusy(false);
    }
  }

  retry(turn, text) {
    if (this.store.busy) return;
    turn.user.remove();
    turn.view.node.remove();
    this.send(text);
  }

  async refresh() {
    try {
      this.store.replace(await this.api.state());
    } catch (error) {
      log.error("state not updated", error);
    }
  }

  async stop() {
    const current = this.abort;
    if (!current) return;
    try {
      for (let attempt = 0; attempt < STOP_RETRIES && this.abort === current; attempt += 1) {
        if ((await this.api.stop()).stopped) break;
        await new Promise((resolve) => setTimeout(resolve, STOP_RETRY_MS));
      }
      setTimeout(() => { if (this.abort === current) current.abort(); }, STOP_TIMEOUT_MS);
    } catch (error) {
      log.error("stop failed", error);
      this.toast.show(tr("Couldn't stop the agent."));
      current.abort();
    }
  }
}
