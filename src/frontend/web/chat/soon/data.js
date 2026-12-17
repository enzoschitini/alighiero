/**
 * Prévia das próximas versões. Só dados: para anunciar algo novo, acrescente um item aqui.
 * `tone` escolhe a cor (lilac, green, amber, blue); `icon` é o id de um símbolo de index.html (`i-<icon>`).
 * `preview` é a cena animada do cartão (ver `preview.js`).
 */
export const HEADLINE = {
  eyebrow: "Coming soon",
  title: "What we are building next",
  text: "Alighiero keeps growing. Here is a first look at what is on its way: the order can change, and two of them you can already peek at in Applications.",
};

export const RELEASES = [
  {
    id: "voice", tone: "lilac", icon: "mic", when: "Next up", status: "In design",
    title: "Talk to your agent in real time",
    text: "The microphone grows up: instead of typing, speak and the agent listens, turns your voice into text as you talk and sends the message for you.",
    points: ["Live transcription while you speak", "Chat with the microphone, no keyboard needed", "Same chats, same history, same sources"],
    preview: "voice",
  },
  {
    id: "images", tone: "green", icon: "image", when: "Soon", status: "Preview available",
    title: "Image Studio, for real",
    text: "Describe what you imagine and get one to four images at a time. Today you can try the screen; soon it will generate the pictures.",
    points: ["Variations, full-size view and download", "Aspect ratio, style, model and quality", "Seed and negative prompt to steer the result"],
    preview: "images",
  },
  {
    id: "content", tone: "amber", icon: "pencil", when: "Soon", status: "Preview available",
    title: "Content Studio, for real",
    text: "Write the idea once and get ready-to-post copy for every channel you pick, in the shape each one expects.",
    points: ["Instagram, LinkedIn, X, Reels, blog and more", "Ground the writing in your own knowledge bases", "Tone, language, length and call to action"],
    preview: "content",
  },
];
