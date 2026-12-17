// Tradução da página. A chave é o texto em inglês do template; o valor é [italiano, português].
// Texto sem entrada fica em inglês. Os artigos e os textos do blog vêm traduzidos de `blog/` e do blog do app.
const TEXTS = {
  // navegação
  "Alighiero blog: notes on AI and agents": ["Il blog di Alighiero: appunti su IA e agenti", "Blog do Alighiero: notas sobre IA e agentes"],
  "About": ["Chi sono", "Sobre"],
  "Made by Enzo Schitini": ["Creato da Enzo Schitini", "Criado por Enzo Schitini"],
  "I started building Alighiero in November 2026. I wanted a project that teaches how to build harnesses and proves that truly important things can be made with AI once you learn to manage its context.": ["Ho iniziato a sviluppare Alighiero a novembre 2026. Volevo un progetto che insegnasse a costruire harness e dimostrasse che con l'IA si possono creare cose davvero importanti, una volta capito come gestirne il contesto.", "Comecei a desenvolver o Alighiero em novembro de 2026. Queria um projeto que ensinasse a construir harnesses e provasse que dá para criar coisas realmente importantes com IA, depois de entender como gerenciar o contexto dela."],
  "Follow my work on GitHub": ["Segui il mio lavoro su GitHub", "Acompanhe meu trabalho no GitHub"],
  "Named after Dante Alighieri": ["Il nome è un omaggio a Dante Alighieri", "Nome em homenagem a Dante Alighieri"],
  "AI Engineer · Project developer": ["AI Engineer · Sviluppatore del progetto", "AI Engineer · Desenvolvedor do projeto"],
  "Connect on LinkedIn": ["Collegati su LinkedIn", "Conecte-se no LinkedIn"],
  "Enzo Schitini, AI Engineer and project developer, on LinkedIn": ["Enzo Schitini, AI Engineer e sviluppatore del progetto, su LinkedIn", "Enzo Schitini, AI Engineer e desenvolvedor do projeto, no LinkedIn"],
  "Dante and Virgil in the mist": ["Dante e Virgilio nella nebbia", "Dante e Virgílio na névoa"],
  "Dante's word for going beyond the human. It is the idea behind Alighiero: reach further with AI agents than you would alone, and keep every step where you can read it.": ["La parola di Dante per andare oltre l'umano. È l'idea di Alighiero: con gli agenti di IA arrivare più lontano di quanto faresti da solo, con ogni passo dove puoi leggerlo.", "A palavra de Dante para ir além do humano. É a ideia do Alighiero: com agentes de IA, chegar mais longe do que se chegaria sozinho, com cada passo onde dá para ler."],
  "Skip to content": ["Vai al contenuto", "Pular para o conteúdo"],
  "Product": ["Prodotto", "Produto"], "Ecosystem": ["Ecosistema", "Ecossistema"], "Run it": ["Avvialo", "Como rodar"], "Questions": ["Domande", "Perguntas"],
  "Language": ["Lingua", "Idioma"], "Main": ["Principale", "Principal"],
  "Alighiero: an ecosystem of AI agents on your computer": ["Alighiero: un ecosistema di agenti di IA sul tuo computer", "Alighiero: um ecossistema de agentes de IA no seu computador"],
  // demo online
  "Or try it online": ["Oppure provalo online", "Ou experimente online"], "Live demo": ["Demo online", "Demo online"], "Open the live demo": ["Apri la demo online", "Abrir a demo online"],
  "A test copy of the web chat runs on Render, so you can see Alighiero working without installing anything.": ["Una copia di prova della chat web gira su Render, così vedi Alighiero in funzione senza installare nulla.", "Uma cópia de teste do chat web roda no Render, para você ver o Alighiero funcionando sem instalar nada."],
  "Free plan": ["Piano gratuito", "Plano gratuito"], "Slow first visit": ["Prima visita lenta", "Primeiro acesso lento"], "Heavy work can crash it": ["I lavori pesanti possono farlo cadere", "Trabalho pesado pode derrubá-lo"],
  "It runs on Render's free plan, as a test. Some things may not work.": ["Gira sul piano gratuito di Render, come prova. Alcune cose potrebbero non funzionare.", "Roda no plano gratuito do Render, como teste. Algumas coisas podem não funcionar."],
  "The server sleeps when nobody uses it, so the first visit takes a while to wake it up.": ["Il server va in pausa quando nessuno lo usa, quindi la prima visita impiega un po' a risvegliarlo.", "O servidor dorme quando ninguém usa, então o primeiro acesso demora um pouco para acordá-lo."],
  "Large files for embedding and very long processing can take the server down. It restarts by itself. Small files work.": ["File grandi da incorporare ed elaborazioni molto lunghe possono far cadere il server. Si riavvia da solo. I file piccoli funzionano.", "Arquivos grandes para embedding e processamentos muito longos podem derrubar o servidor. Ele reinicia sozinho. Arquivos pequenos funcionam."],
  // abertura
  "Open source": ["Open source", "Código aberto"], "Web chat": ["Chat web", "Chat web"], "Terminal": ["Terminale", "Terminal"], "Tracing dashboard": ["Dashboard di tracing", "Painel de tracing"], "Apps": ["App", "Apps"],
  "Meet": ["Ecco", "Conheça o"], "Run": ["Usa i modelli", "Use modelos"], "and": ["e", "e"],
  "models in one ecosystem of AI agents on your computer. Agents plan, hand off work, use tools and show you every step.": ["in un unico ecosistema di agenti di IA sul tuo computer. Gli agenti pianificano, si passano il lavoro, usano strumenti e ti mostrano ogni passo.", "num único ecossistema de agentes de IA no seu computador. Os agentes planejam, passam tarefas uns aos outros, usam ferramentas e mostram cada passo."],
  "Get it on GitHub": ["Scaricalo da GitHub", "Baixar no GitHub"], "How to run it": ["Come avviarlo", "Como rodar"],
  "Mosaic of illustrations": ["Mosaico di illustrazioni", "Mosaico de ilustrações"], "Screens of the app": ["Schermate dell'applicazione", "Telas da aplicação"], "Enlarge this screenshot": ["Ingrandisci questa schermata", "Ampliar esta captura"],
  "Pause the mosaic": ["Ferma il mosaico", "Pausar o mosaico"], "Play the mosaic": ["Riprendi il mosaico", "Retomar o mosaico"],
  "Screens captured from the code in the repository. The conversation and trace data are samples.": ["Schermate catturate dal codice del repository. La conversazione e i dati di tracing sono di esempio.", "Telas capturadas a partir do código do repositório. A conversa e os dados de tracing são de exemplo."],
  // capturas
  "New chat": ["Nuova chat", "Nova conversa"], "Trace of a run": ["Trace di un'esecuzione", "Trace de uma execução"], "Usage and cost": ["Uso e costi", "Uso e custo"], "Knowledge": ["Conoscenza", "Conhecimento"], "Applications": ["Applicazioni", "Aplicativos"],
  "Each answer keeps its trail: which subagent ran, which tool it used, how long it took and the sources.": ["Ogni risposta conserva la sua traccia: quale subagente ha lavorato, quale strumento ha usato, quanto ci ha messo e le fonti.", "Cada resposta guarda o rastro: qual subagente rodou, qual ferramenta usou, quanto tempo levou e as fontes."],
  "Start from a blank box or a suggestion. Conversations are saved on your computer.": ["Parti da un campo vuoto o da un suggerimento. Le conversazioni restano sul tuo computer.", "Comece do zero ou por uma sugestão. As conversas ficam salvas no seu computador."],
  "Every model call and tool call on a timeline, with tokens and cost.": ["Ogni chiamata al modello e agli strumenti su una linea del tempo, con token e costo.", "Cada chamada ao modelo e às ferramentas numa linha do tempo, com tokens e custo."],
  "Error rate, latency, tokens and spend across your runs.": ["Tasso di errore, latenza, token e spesa di tutte le esecuzioni.", "Taxa de erro, latência, tokens e gasto das suas execuções."],
  "Focused tools for one job each. Parser works today; Image Studio and Content Studio are previews for now.": ["Strumenti mirati, uno per ogni compito. Il Parser funziona già oggi; Image Studio e Content Studio sono per ora anteprime.", "Ferramentas focadas, uma para cada tarefa. O Parser já funciona hoje; Image Studio e Content Studio são prévias por enquanto."],
  "Group documents into bases and tick the ones an agent may search.": ["Raggruppa i documenti in basi e spunta quelle che l'agente può consultare.", "Agrupe documentos em bases e marque as que o agente pode consultar."],
  // passagem de tarefa
  "Laura hands a task to a researcher": ["Laura affida un compito a un ricercatore", "Laura passa uma tarefa a um pesquisador"],
  "Research dynamic subagents. Researcher, can you take it?": ["Cerca i subagenti dinamici. Researcher, ci pensi tu?", "Pesquise subagentes dinâmicos. Researcher, pode pegar essa?"],
  "One ecosystem for AI agents and focused apps. It runs on your computer, with your keys, and you can read everything it did.": ["Un unico ecosistema di agenti di IA e applicazioni mirate. Gira sul tuo computer, con le tue chiavi, e puoi leggere tutto quello che ha fatto.", "Um só ecossistema de agentes de IA e aplicações focadas. Roda no seu computador, com as suas chaves, e você pode ler tudo o que ele fez."],
  // cartões
  "# Explain dynamic subagents": ["# Spiega i subagenti dinamici", "# Explique subagentes dinâmicos"],
  "Researcher, find how Deep Agents defines dynamic subagents.": ["Researcher, trova come Deep Agents definisce i subagenti dinamici.", "Researcher, descubra como o Deep Agents define subagentes dinâmicos."],
  "Laura gave the task to researcher": ["Laura ha affidato il compito a researcher", "Laura passou a tarefa para researcher"],
  "Searching the web with internet_search. Subagents can be dispatched from code with task().": ["Cerco sul web con internet_search. I subagenti si possono avviare dal codice con task().", "Buscando na web com internet_search. Subagentes podem ser disparados por código com task()."],
  "A dynamic subagent is one the main agent starts from code. Sources below.": ["Un subagente dinamico è quello che l'agente principale avvia dal codice. Fonti qui sotto.", "Um subagente dinâmico é o que o agente principal inicia por código. Fontes abaixo."],
  "Agents work as a team": ["Gli agenti lavorano in squadra", "Os agentes trabalham em equipe"],
  "The main agent has its own prompts and tools, and delegates to subagents with theirs. Each one has a cap on model calls, so a stuck agent cannot run up the bill.": ["L'agente principale ha i suoi prompt e strumenti e delega a subagenti che hanno i loro. Ognuno ha un limite di chiamate al modello, così un agente bloccato non fa salire il conto.", "O agente principal tem seus prompts e ferramentas e delega a subagentes que têm os deles. Cada um tem um teto de chamadas ao modelo, então um agente travado não estoura a conta."],
  "Use the models you have": ["Usa i modelli che hai", "Use os modelos que você já tem"],
  "OpenAI, Anthropic, Gemini and Groq, written as": ["OpenAI, Anthropic, Gemini e Groq, scritti come", "OpenAI, Anthropic, Gemini e Groq, escritos como"],
  "Stored on your computer": ["Salvato sul tuo computer", "Guardado no seu computador"],
  "Chats, files and traces stay in a local folder. Prompts go to your model provider, knowledge bases to Pinecone.": ["Chat, file e trace restano in una cartella locale. I prompt vanno al fornitore del modello, le basi di conoscenza a Pinecone.", "Conversas, arquivos e traces ficam numa pasta local. Os prompts vão para o provedor do modelo, as bases de conhecimento para o Pinecone."],
  "Now compare the two approaches in a table.": ["Ora confronta i due approcci in una tabella.", "Agora compare as duas abordagens numa tabela."],
  "Done. Same conversation, same files, new model.": ["Fatto. Stessa conversazione, stessi file, modello nuovo.", "Pronto. Mesma conversa, mesmos arquivos, modelo novo."],
  "Change the model, keep the conversation": ["Cambia modello, tieni la conversazione", "Troque o modelo, mantenha a conversa"],
  "Switch in the middle of a chat. Memory, attachments and the trace carry on.": ["Cambia nel mezzo di una chat. Memoria, allegati e trace continuano.", "Troque no meio da conversa. Memória, anexos e trace continuam."],
  "Your question": ["La tua domanda", "Sua pergunta"], "Deep research mode": ["Modalità ricerca approfondita", "Modo pesquisa profunda"],
  "Splits it into up to 3 parts": ["La divide in massimo 3 parti", "Divide em até 3 partes"],
  "Opens the pages": ["Apre le pagine", "Abre as páginas"], "Reads your files": ["Legge i tuoi file", "Lê os seus arquivos"],
  "Report": ["Rapporto", "Relatório"], "With sources and gaps": ["Con fonti e lacune", "Com fontes e lacunas"],
  "Research workflows": ["Flussi di ricerca", "Fluxos de pesquisa"],
  "Laura Deep plans, sends researchers out in parallel and writes a sourced report. It takes a few minutes and costs more.": ["Laura Deep pianifica, manda i ricercatori in parallelo e scrive un rapporto con le fonti. Richiede qualche minuto e costa di più.", "A Laura Deep planeja, envia pesquisadores em paralelo e escreve um relatório com fontes. Leva alguns minutos e custa mais."],
  "Your files as knowledge": ["I tuoi file come conoscenza", "Seus arquivos como conhecimento"],
  "Group documents into bases and tick the ones an agent may search. Needs a Pinecone account.": ["Raggruppa i documenti in basi e spunta quelle che l'agente può consultare. Serve un account Pinecone.", "Agrupe documentos em bases e marque as que o agente pode consultar. Precisa de uma conta no Pinecone."],
  "Also in the terminal": ["Anche nel terminale", "Também no terminal"],
  "Chat, watch the event stream, or open the tracing dashboard.": ["Chatta, segui il flusso degli eventi o apri la dashboard di tracing.", "Converse, acompanhe o fluxo de eventos ou abra o painel de tracing."],
  // $0
  "Free and open source": ["Gratuito e open source", "Gratuito e de código aberto"], "0 dollars": ["0 dollari", "0 dólares"],
  "Runs on your computer": ["Gira sul tuo computer", "Roda no seu computador"], "You only pay your model provider": ["Paghi solo il fornitore del modello", "Você só paga o provedor do modelo"],
  "Get the code": ["Prendi il codice", "Pegar o código"],
  // ecossistema
  "The Alighiero ecosystem": ["L'ecosistema Alighiero", "O ecossistema Alighiero"],
  "Agents, a dashboard and apps that share one base.": ["Agenti, una dashboard e app con la stessa base.", "Agentes, um painel e apps sobre a mesma base."],
  "Three work today, two are interface previews, and more will come.": ["Tre funzionano già, due sono anteprime di interfaccia e altre arriveranno.", "Três já funcionam, dois são prévias de interface e outros virão."],
  "Chat and agents": ["Chat e agenti", "Chat e agentes"], "The next app": ["La prossima app", "O próximo app"],
  "Works today": ["Funziona già", "Já funciona"], "Interface preview": ["Anteprima", "Prévia da interface"], "Coming": ["In arrivo", "Em breve"],
  "Chat with": ["Chatta con", "Converse com"], "your agents": ["i tuoi agenti", "seus agentes"],
  "Laura Quick for everyday questions, Laura Deep for research. In the browser or the terminal.": ["Laura Quick per le domande di tutti i giorni, Laura Deep per la ricerca. Nel browser o nel terminale.", "Laura Quick para perguntas do dia a dia, Laura Deep para pesquisa. No navegador ou no terminal."],
  "See every": ["Guarda ogni", "Veja cada"], "run": ["esecuzione", "execução"],
  "Model calls, tool calls, time, tokens and cost, on a local dashboard.": ["Chiamate al modello e agli strumenti, tempi, token e costo su una dashboard locale.", "Chamadas ao modelo e às ferramentas, tempo, tokens e custo num painel local."],
  "Parser: text": ["Parser: testo", "Parser: texto"], "into JSON": ["in JSON", "em JSON"],
  "Draw the fields you want, paste the text and get JSON checked against your schema.": ["Disegna i campi che vuoi, incolla il testo e ottieni un JSON verificato sul tuo schema.", "Desenhe os campos que quer, cole o texto e receba um JSON conferido com o seu schema."],
  "The screen is built, with size, style and quality controls. It does not call an image model yet.": ["La schermata c'è, con controlli di formato, stile e qualità. Non chiama ancora un modello di immagini.", "A tela está pronta, com controles de tamanho, estilo e qualidade. Ainda não chama um modelo de imagem."],
  "One idea, a draft for each channel. The screen is built; the writing behind it is not connected yet.": ["Un'idea, una bozza per ogni canale. La schermata c'è; la scrittura non è ancora collegata.", "Uma ideia, um rascunho para cada canal. A tela está pronta; a escrita ainda não está conectada."],
  "The next": ["La prossima", "A próxima"], "application": ["applicazione", "aplicação"],
  "The project is built to grow: a new app is registered in three small places.": ["Il progetto è fatto per crescere: una nuova app si registra in tre piccoli punti.", "O projeto foi feito para crescer: um app novo é registrado em três pontos pequenos."],
  // rodar
  "Run Alighiero": ["Avvia Alighiero", "Rode o Alighiero"],
  "You need Python 3.14 or newer,": ["Ti servono Python 3.14 o superiore,", "Você precisa de Python 3.14 ou mais novo,"],
  "and an OpenAI API key, used by the default model.": ["e una chiave API di OpenAI, usata dal modello predefinito.", "e uma chave de API da OpenAI, usada pelo modelo padrão."],
  "Clone the repository": ["Clona il repository", "Clone o repositório"], "Install the dependencies": ["Installa le dipendenze", "Instale as dependências"], "Add your keys": ["Aggiungi le chiavi", "Adicione suas chaves"], "Open the chat": ["Apri la chat", "Abra o chat"],
  "Copy": ["Copia", "Copiar"], "Copied": ["Copiato", "Copiado"], "Selected": ["Selezionato", "Selecionado"],
  "Fill in": ["Compila", "Preencha"], ". Add": [". Aggiungi", ". Adicione"], "for web search and": ["per la ricerca web e", "para busca na web e"], "for knowledge bases.": ["per le basi di conoscenza.", "para as bases de conhecimento."],
  "It opens at": ["Si apre su", "Abre em"], "and listens only to your computer.": ["e accetta solo il tuo computer.", "e só atende o seu computador."],
  // perguntas
  "Short answers about price, setup, models and your data.": ["Risposte brevi su prezzo, installazione, modelli e dati.", "Respostas curtas sobre preço, instalação, modelos e dados."],
  "Ask something else on GitHub": ["Fai un'altra domanda su GitHub", "Perguntar outra coisa no GitHub"],
  "Is it free?": ["È gratis?", "É de graça?"],
  "The code is open source under Apache 2.0. Model calls, web search and Pinecone are billed by those services, according to what you use.": ["Il codice è open source con licenza Apache 2.0. Modelli, ricerca web e Pinecone si pagano ai rispettivi servizi, in base all'uso.", "O código é aberto, sob a licença Apache 2.0. Os modelos, a busca na web e o Pinecone são cobrados por esses serviços, conforme o uso."],
  "Which keys do I need?": ["Quali chiavi mi servono?", "De quais chaves eu preciso?"],
  "An OpenAI key is enough to start, because the default model is from OpenAI. Tavily adds web search and Pinecone adds knowledge bases. Other providers need their own key.": ["Per iniziare basta una chiave OpenAI, perché il modello predefinito è di OpenAI. Tavily aggiunge la ricerca web e Pinecone le basi di conoscenza. Gli altri fornitori richiedono la loro chiave.", "Uma chave da OpenAI basta para começar, porque o modelo padrão é da OpenAI. O Tavily adiciona busca na web e o Pinecone, bases de conhecimento. Outros provedores precisam da própria chave."],
  "Where does my data go?": ["Dove vanno i miei dati?", "Para onde vão meus dados?"],
  "Conversations, attachments and traces are saved under": ["Conversazioni, allegati e trace vengono salvati in", "Conversas, anexos e traces são salvos em"],
  "on your machine. Your prompts are sent to the model provider you chose, and knowledge base content to Pinecone.": ["sul tuo computer. I prompt vengono inviati al fornitore che hai scelto e i contenuti delle basi a Pinecone.", "na sua máquina. Os prompts são enviados ao provedor que você escolheu, e o conteúdo das bases ao Pinecone."],
  "What can the agents touch?": ["Cosa possono toccare gli agenti?", "No que os agentes podem mexer?"],
  "For files, the agent sees a workspace folder and its own prompts, which are read only. The web chat and the dashboard listen only to your computer.": ["Per i file, l'agente vede una cartella di lavoro e i suoi prompt, in sola lettura. La chat web e la dashboard accettano solo il tuo computer.", "Em arquivos, o agente vê uma pasta de trabalho e os próprios prompts, só para leitura. O chat web e o painel só atendem o seu computador."],
  "What works today?": ["Cosa funziona già?", "O que já funciona?"],
  "The two agents, the web chat, the terminal, the tracing dashboard and the Parser. Image Studio and Content Studio are interface previews with simulated results.": ["I due agenti, la chat web, il terminale, la dashboard di tracing e il Parser. Image Studio e Content Studio sono anteprime con risultati simulati.", "Os dois agentes, o chat web, o terminal, o painel de tracing e o Parser. Image Studio e Content Studio são prévias de interface com resultados simulados."],
  "Is it in English?": ["È in inglese?", "É em inglês?"],
  "The whole platform is in English: the web chat, the terminal and the tracing dashboard. Only the blog is also available in Portuguese and Italian, and the code comments are in Portuguese.": ["Tutta la piattaforma è in inglese: chat web, terminale e dashboard di tracing. Solo il blog è disponibile anche in portoghese e italiano, e i commenti del codice sono in portoghese.", "Toda a plataforma é em inglês: o chat web, o terminal e o painel de tracing. Só o blog também está disponível em português e italiano, e os comentários do código são em português."],
  // blog, chamada e rodapé
  "From the blog": ["Dal blog", "Do blog"], "All posts": ["Tutti gli articoli", "Todos os posts"], "min read": ["min di lettura", "min de leitura"],
  "Clone it and watch": ["Clonalo e guarda", "Clone e veja"], "your AI agents": ["i tuoi agenti di IA", "seus agentes de IA"], "work": ["al lavoro", "trabalharem"],
  "AI agents on your own computer. Plan, delegate, use tools and read every step.": ["Agenti di IA sul tuo computer. Pianificano, delegano, usano strumenti e puoi leggere ogni passo.", "Agentes de IA no seu próprio computador. Planejam, delegam, usam ferramentas e você lê cada passo."],
  "Get Alighiero on GitHub": ["Scarica Alighiero da GitHub", "Baixar o Alighiero no GitHub"],
  "Features": ["Funzionalità", "Recursos"], "Resources": ["Risorse", "Links"], "Source code": ["Codice sorgente", "Código-fonte"], "Issues": ["Segnalazioni", "Issues"], "License": ["Licenza", "Licença"], "Built with": ["Fatto con", "Feito com"],
  "Named after Dante Alighieri": ["Il nome viene da Dante Alighieri", "O nome vem de Dante Alighieri"],
  "Close": ["Chiudi", "Fechar"], "Previous": ["Precedente", "Anterior"], "Next": ["Successiva", "Próxima"], "Enlarged picture": ["Immagine ingrandita", "Imagem ampliada"],
};
const LOCALES = { en: "en-GB", it: "it-IT", pt: "pt-BR" };
const saved = () => { try { return localStorage.getItem("alighiero:lang"); } catch { return null; } };
let lang = new URLSearchParams(location.search).get("lang") ?? saved() ?? "en";
if (!LOCALES[lang]) lang = "en";
const t = (text) => (lang === "en" ? text : TEXTS[text]?.[lang === "it" ? 0 : 1] ?? text);

/** Guarda o inglês de cada texto e atributo da página e aplica o idioma escolhido (agora e a cada troca). */
function translatePage(onChange) {
  const skip = "script,style,pre,code,svg,.wall,#blog,#latest,#screen-text,#screen-name,#wall-toggle,.cmd button,.lang ul,#lang-code";
  const texts = [], attributes = [];
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let node = walker.nextNode(); node; node = walker.nextNode()) {
    const [, before, text, after] = node.nodeValue.match(/^(\s*)([\s\S]*?)(\s*)$/);
    if (text && !node.parentElement.closest(skip)) texts.push({ node, before, text: text.replace(/\s+/g, " "), after });
  }
  for (const node of document.querySelectorAll("[aria-label],[data-name]")) {
    if (node.closest("#blog")) continue;
    for (const name of ["aria-label", "data-name"]) if (node.hasAttribute(name)) attributes.push({ node, name, text: node.getAttribute(name) });
  }
  const title = document.title;
  const switcher = document.getElementById("lang");
  function apply(next) {
    lang = next;
    for (const item of texts) item.node.nodeValue = item.before + t(item.text) + item.after;
    for (const item of attributes) item.node.setAttribute(item.name, t(item.text));
    document.title = t(title);
    document.documentElement.lang = lang === "pt" ? "pt-BR" : lang;
    const option = switcher.querySelector(`[data-lang="${lang}"]`);
    switcher.querySelectorAll("button").forEach((button) => button.setAttribute("aria-pressed", String(button === option)));
    document.getElementById("lang-flag").replaceChildren(option.querySelector("svg").cloneNode(true));
    document.getElementById("lang-code").textContent = lang.toUpperCase();
    onChange();
  }
  switcher.addEventListener("click", (event) => {
    const button = event.target.closest("button[data-lang]");
    if (!button) return;
    switcher.open = false;
    try { localStorage.setItem("alighiero:lang", button.dataset.lang); } catch { /* sem armazenamento: vale só nesta visita */ }
    apply(button.dataset.lang);
  });
  document.addEventListener("click", (event) => { if (!switcher.contains(event.target)) switcher.open = false; });
  switcher.addEventListener("keydown", (event) => { if (event.key === "Escape") switcher.open = false; });
  apply(lang);
  // devolve o que ficou sem tradução, para conferência
  return texts.concat(attributes).map((item) => item.text).filter((text) => !(text in TEXTS));
}
