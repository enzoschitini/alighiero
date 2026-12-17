import { tr } from "../js/core/i18n.js";

/**
 * Prévia das próximas versões. Só dados: para anunciar algo novo, acrescente um item aqui.
 * `tone` escolhe a cor (lilac, green, amber, blue); `icon` é o id de um símbolo de index.html (`i-<icon>`).
 * `preview` é a cena animada do cartão (ver `preview.js`).
 */
export const HEADLINE = {
  eyebrow: tr("Coming soon"),
  title: tr("What we are building next"),
  text: tr("Alighiero keeps growing. Here is a first look at what is on its way: the order can change, and two of them you can already peek at in Applications."),
};

export const RELEASES = [
  {
    id: "voice", tone: "lilac", icon: "mic", when: tr("Next up"), status: tr("In design"),
    title: tr("Talk to your agent in real time"),
    text: tr("The microphone grows up: instead of typing, speak and the agent listens, turns your voice into text as you talk and sends the message for you."),
    points: [tr("Live transcription while you speak"), tr("Chat with the microphone, no keyboard needed"), tr("Same chats, same history, same sources")],
    preview: "voice",
  },
  {
    id: "images", tone: "green", icon: "image", when: tr("Soon"), status: tr("Preview available"),
    title: tr("Image Studio, for real"),
    text: tr("Describe what you imagine and get one to four images at a time. Today you can try the screen; soon it will generate the pictures."),
    points: [tr("Variations, full-size view and download"), tr("Aspect ratio, style, model and quality"), tr("Seed and negative prompt to steer the result")],
    preview: "images",
  },
  {
    id: "content", tone: "amber", icon: "pencil", when: tr("Soon"), status: tr("Preview available"),
    title: tr("Content Studio, for real"),
    text: tr("Write the idea once and get ready-to-post copy for every channel you pick, in the shape each one expects."),
    points: [tr("Instagram, LinkedIn, X, Reels, blog and more"), tr("Ground the writing in your own knowledge bases"), tr("Tone, language, length and call to action")],
    preview: "content",
  },
];
