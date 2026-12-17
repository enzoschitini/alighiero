/**
 * Idioma do blog. Dicionário próprio porque o site público também usa este módulo: lá o seletor do site
 * chama `setLanguage`; no app, `js/main.js` passa o idioma das configurações (`js/core/i18n.js`).
 * A chave de `TEXTS` é o texto em inglês; o valor é [português, italiano].
 */

const TEXTS = {
  "Notes on AI, agents and the machinery behind them": ["Notas sobre IA, agentes e o que há por trás deles", "Appunti su IA, agenti e ciò che c'è dietro"],
  "Search posts": ["Buscar artigos", "Cerca articoli"],
  "All": ["Todos", "Tutti"],
  "Categories": ["Categorias", "Categorie"],
  "Topic": ["Tema", "Tema"],
  "post": ["artigo", "articolo"],
  "posts": ["artigos", "articoli"],
  "min read": ["min de leitura", "min di lettura"],
  "Featured": ["Destaque", "In evidenza"],
  "Read": ["Ler", "Leggi"],
  "Read the post": ["Ler o artigo", "Leggi l'articolo"],
  "Latest": ["Mais recentes", "Ultimi"],
  "Browse by topic": ["Explore por tema", "Esplora per tema"],
  "Keep reading": ["Continue lendo", "Continua a leggere"],
  "On this page": ["Neste artigo", "In questo articolo"],
  "Newer": ["Mais novo", "Più recente"],
  "Older": ["Mais antigo", "Meno recente"],
  "More posts": ["Mais artigos", "Altri articoli"],
  "Copy link": ["Copiar link", "Copia link"],
  "Link copied.": ["Link copiado.", "Link copiato."],
  "Could not copy the link.": ["Não deu para copiar o link.", "Impossibile copiare il link."],
  "Loading…": ["Carregando…", "Caricamento…"],
  "No posts found": ["Nenhum artigo encontrado", "Nessun articolo trovato"],
  "Try another word, or pick a category.": ["Tente outra palavra ou escolha uma categoria.", "Prova un'altra parola o scegli una categoria."],
  "No posts in this topic yet": ["Ainda não há artigos neste tema", "Ancora nessun articolo su questo tema"],
  "New ones show up here.": ["Os novos aparecem aqui.", "I nuovi compariranno qui."],
  "Category not found": ["Categoria não encontrada", "Categoria non trovata"],
  "This category does not exist.": ["Essa categoria não existe.", "Questa categoria non esiste."],
  "Post not found": ["Artigo não encontrado", "Articolo non trovato"],
  "This post does not exist.": ["Esse artigo não existe.", "Questo articolo non esiste."],
  "Could not load the blog": ["Não foi possível carregar o blog", "Impossibile caricare il blog"],
  "Check your connection and reload the page.": ["Confira a conexão e recarregue a página.", "Controlla la connessione e ricarica la pagina."],
};

const LOCALES = { en: "en-GB", pt: "pt-BR", it: "it-IT" };

let current = "en";

export const language = () => current;
export const setLanguage = (code) => { current = code in LOCALES ? code : "en"; };
export const locale = () => LOCALES[current];
export const tr = (text) => (current === "en" ? text : TEXTS[text]?.[current === "pt" ? 0 : 1] ?? text);
export const countLabel = (count) => `${count} ${tr(count === 1 ? "post" : "posts")}`;
