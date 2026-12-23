// Les données des champions viennent directement de Riot : la page n'attend pas notre serveur.
const DDRAGON = "https://ddragon.leagueoflegends.com";
const LANG = "fr_FR";
const KEYS = ["Q", "W", "E", "R"];
const EXAMPLES = [["Gwen", "Darius"], ["Ahri", "Zed"], ["Jinx", "Caitlyn"], ["Thresh", "Blitzcrank"]];
const HOME_TITLE = "Prépare ta lane avant la partie";

const $ = (id) => document.getElementById(id);
const state = { version: "", champions: {}, ids: { me: null, enemy: null }, picking: "me" };
const details = new Map();
const briefings = new Map();

async function getJson(path) {
  const response = await fetch(`${DDRAGON}/${path}`);
  if (!response.ok) throw new Error(`Riot ${response.status}`);
  return response.json();
}

// textContent partout : aucun texte reçu n'est interprété comme du HTML
function el(tag, props = {}, ...children) {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...children);
  return node;
}

function cleanText(html) {
  const doc = new DOMParser().parseFromString(html.replaceAll("<", " <"), "text/html");
  return doc.body.textContent.replace(/\s+/g, " ").trim();
}

function loadDetail(id) {
  if (!details.has(id)) {
    const promise = getJson(`cdn/${state.version}/data/${LANG}/champion/${id}.json`).then(({ data }) => {
      const { passive, spells } = data[id];
      return [
        { key: "Passif", name: passive.name, text: cleanText(passive.description), image: `passive/${passive.image.full}` },
        ...spells.map((spell, i) => ({
          key: KEYS[i],
          name: cleanText(spell.name),
          text: cleanText(spell.description),
          cooldown: spell.cooldownBurn === "0" ? "" : spell.cooldownBurn,
          image: `spell/${spell.image.full}`,
        })),
      ];
    });
    promise.catch(() => details.delete(id));
    details.set(id, promise);
  }
  return details.get(id);
}

function setStatus(text, isError = false) {
  $("status").textContent = text;
  $("status").classList.toggle("error", isError);
}

const matchupKey = () => `${state.ids.me}-${state.ids.enemy}`;

function spellCard(spell, text = spell.text) {
  const title = el("h3", {}, spell.name);
  if (spell.cooldown) title.append(el("span", { className: "cd" }, ` · ${spell.cooldown} s`));
  return el("div", { className: "spell" },
    el("img", { src: `${DDRAGON}/cdn/${state.version}/img/${spell.image}`, alt: "", loading: "lazy", width: 52, height: 52 }),
    el("div", {}, title, el("p", {}, text)));
}

function showSide(side) {
  const champion = state.champions[state.ids[side]];
  const button = $(`pick-${side}`);
  button.classList.toggle("vacant", !champion);
  button.querySelector("u").textContent = champion ? "Changer" : "Choisir";
  if (!champion) {
    button.querySelector("b").textContent = side === "me" ? "Ton champion" : "Ton adversaire";
    button.querySelector("i").textContent = "";
    return;
  }
  button.querySelector("b").textContent = champion.name;
  button.querySelector("i").textContent = champion.title;
  const splash = button.querySelector(".splash");
  const src = `${DDRAGON}/cdn/img/champion/splash/${champion.id}_0.jpg`;
  if (splash.src !== src) {
    splash.classList.remove("ready");
    splash.onload = () => splash.classList.add("ready");
    splash.src = src;
  }
}

// Accueil tant qu'il manque un champion, duel dès que les deux sont choisis
function render({ push = false } = {}) {
  const ready = Boolean(state.ids.me && state.ids.enemy);
  document.body.classList.toggle("home", !ready);
  showSide("me");
  showSide("enemy");
  setStatus("");
  resetButton();
  $("briefing").hidden = true;
  $("spells").hidden = true;
  $("examples").hidden = ready;
  const url = ready ? `?${new URLSearchParams(state.ids)}` : location.pathname;
  history[push ? "pushState" : "replaceState"](null, "", url);
  if (ready) {
    showMatchup();
  } else {
    $("headline").textContent = HOME_TITLE;
    document.title = "LoL Matchup Coach";
  }
}

function readUrl() {
  const params = new URLSearchParams(location.search);
  const [me, enemy] = [params.get("me"), params.get("enemy")];
  const valid = me !== enemy && Object.hasOwn(state.champions, me) && Object.hasOwn(state.champions, enemy);
  state.ids = valid ? { me, enemy } : { me: null, enemy: null };
}

async function showMatchup() {
  const key = matchupKey();
  const duel = `${state.champions[state.ids.me].name} contre ${state.champions[state.ids.enemy].name}`;
  $("headline").textContent = duel;
  document.title = `${duel} · LoL Matchup Coach`;
  try {
    const [mine, theirs] = await Promise.all([loadDetail(state.ids.me), loadDetail(state.ids.enemy)]);
    if (key !== matchupKey()) return; // un autre matchup a été choisi entre-temps
    $("spell-rows").replaceChildren(...mine.map((spell, i) =>
      el("div", { className: "row" }, spellCard(spell),
        el("div", { className: spell.key.length > 1 ? "key long" : "key" }, spell.key), spellCard(theirs[i]))));
    $("spells").hidden = false;
    if (briefings.has(key)) showBriefing(briefings.get(key), theirs);
    else $("action").hidden = false;
  } catch {
    if (key === matchupKey()) setStatus("Impossible de charger ces champions chez Riot. Recharge la page.", true);
  }
}

function resetButton() {
  $("generate").disabled = false;
  $("generate").textContent = "Générer le briefing";
  $("action").hidden = true;
}

async function generate() {
  const key = matchupKey();
  $("generate").disabled = true;
  $("generate").textContent = "Briefing en cours…";
  setStatus("");
  try {
    const response = await fetch(`/api/briefing?${new URLSearchParams({ ...state.ids, patch: state.version })}`);
    const body = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(body.error);
    briefings.set(key, body);
    const theirs = await loadDetail(key.split("-")[1]);
    if (key !== matchupKey()) return;
    showBriefing(body, theirs);
    $("briefing").focus({ preventScroll: true });
    $("briefing").scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
  } catch (error) {
    if (key !== matchupKey()) return;
    resetButton();
    $("action").hidden = false;
    // un message vide ou technique (réseau coupé) n'aide personne
    const known = error instanceof TypeError ? "" : error.message;
    setStatus(known || "Le briefing n'a pas pu arriver. Vérifie ta connexion et réessaie.", true);
  }
}

function showBriefing(briefing, theirs) {
  const me = state.champions[state.ids.me].name;
  const enemy = state.champions[state.ids.enemy].name;
  const labels = { moi: `Avantage ${me}`, ennemi: `Avantage ${enemy}`, égal: "Égalité" };
  const byKey = Object.fromEntries(theirs.map((spell) => [spell.key, spell]));
  const list = (tag, items) => el(tag, {}, ...items.map((item) => el("li", {}, item)));

  $("briefing").replaceChildren(
    el("p", { className: "lead" }, briefing.resume),
    el("div", {}, el("h2", {}, "Qui est fort, et quand"),
      el("div", { className: "spikes" }, ...briefing.power_spikes.map((spike) =>
        el("div", { className: `spike ${spike.avantage}` },
          el("b", {}, spike.moment), el("small", {}, labels[spike.avantage]), el("p", {}, spike.explication))))),
    el("div", { className: "columns" },
      el("div", {}, el("h2", {}, "Quand engager"), list("ul", briefing.quand_engager)),
      el("div", {}, el("h2", {}, "À retenir"), list("ol", briefing.tips))),
    el("div", {}, el("h2", {}, `Les sorts de ${enemy} à surveiller`),
      el("div", { className: "watch" }, ...briefing.sorts_a_surveiller
        .filter((item) => byKey[item.touche])
        .map((item) => {
          const spell = byKey[item.touche];
          return spellCard({ ...spell, name: `${spell.key} · ${spell.name}` }, item.conseil);
        }))),
    el("p", { className: "note" }, "Rédigé par une IA à partir des sorts officiels : elle peut se tromper."),
  );
  $("action").hidden = true;
  $("briefing").hidden = false;
}

// Choix du champion
const normalize = (text) => text.normalize("NFD").replace(/[\u0300-\u036f]|[^a-z0-9]/gi, "").toLowerCase();

function openPicker(side) {
  state.picking = side;
  $("picker-title").textContent = side === "me" ? "Ton champion" : "Ton adversaire";
  $("search").value = "";
  filterGrid();
  for (const button of $("grid").children) {
    button.toggleAttribute("aria-current", button.dataset.id === state.ids[side]);
  }
  $("picker").showModal();
  $("picker").scrollTop = 0;
  $("search").focus();
}

function filterGrid() {
  const search = normalize($("search").value);
  let found = 0;
  for (const button of $("grid").children) {
    button.hidden = !button.dataset.search.includes(search);
    if (!button.hidden) found += 1;
  }
  $("empty").hidden = found > 0;
}

function choose(id) {
  const other = state.picking === "me" ? "enemy" : "me";
  const fromHome = document.body.classList.contains("home");
  // choisir le champion d'en face revient à inverser les rôles
  if (state.ids[other] === id) state.ids[other] = state.ids[state.picking];
  state.ids[state.picking] = id;
  $("picker").close();
  render({ push: fromHome && Boolean(state.ids[other]) });
  if (!state.ids[other]) openPicker(other); // depuis l'accueil, on enchaîne sur l'autre champion
}

function buildExamples() {
  const portrait = (id) => el("img", { src: `${DDRAGON}/cdn/img/champion/loading/${id}_0.jpg`, alt: "", loading: "lazy" });
  $("duels").replaceChildren(...EXAMPLES.filter((duel) => duel.every((id) => state.champions[id])).map(([me, enemy]) => {
    const button = el("button", { type: "button", className: "duel" },
      el("span", { className: "art" }, portrait(me), portrait(enemy)),
      el("strong", {}, `${state.champions[me].name} contre ${state.champions[enemy].name}`));
    button.onclick = () => { state.ids = { me, enemy }; render({ push: true }); scrollTo(0, 0); };
    return button;
  }));
}

function buildGrid() {
  $("grid").replaceChildren(...Object.values(state.champions).map((champion) => {
    const button = el("button", { type: "button" },
      el("img", { src: `${DDRAGON}/cdn/${state.version}/img/champion/${champion.id}.png`, alt: "", loading: "lazy", width: 68, height: 68 }),
      champion.name);
    button.dataset.id = champion.id;
    button.dataset.search = `${normalize(champion.name)} ${champion.id.toLowerCase()}`;
    button.onclick = () => choose(champion.id);
    return button;
  }));
}

async function start() {
  try {
    [state.version] = await getJson("api/versions.json");
    const { data } = await getJson(`cdn/${state.version}/data/${LANG}/champion.json`);
    const sorted = Object.values(data).sort((a, b) => a.name.localeCompare(b.name, "fr"));
    state.champions = Object.fromEntries(sorted.map(({ id, name, title }) => [id, { id, name, title }]));
  } catch {
    setStatus("Les serveurs de Riot ne répondent pas. Recharge la page dans quelques minutes.", true);
    return;
  }
  $("patch").textContent = `Données : Riot Data Dragon, patch ${state.version}.`;
  buildGrid();
  buildExamples();
  $("pick-me").onclick = () => openPicker("me");
  $("pick-enemy").onclick = () => openPicker("enemy");
  $("swap").onclick = () => { state.ids = { me: state.ids.enemy, enemy: state.ids.me }; render(); };
  $("generate").onclick = generate;
  $("search").oninput = filterGrid;
  $("search").onkeydown = (event) => {
    if (event.key !== "Enter") return;
    event.preventDefault(); // sinon la touche rouvre la fenêtre, une fois le focus revenu sur le bouton
    const first = [...$("grid").children].find((button) => !button.hidden);
    if (first) choose(first.dataset.id);
  };
  $("picker-close").onclick = () => $("picker").close();
  $("picker").onclick = (event) => { if (event.target === $("picker")) $("picker").close(); };
  addEventListener("popstate", () => { $("picker").close(); readUrl(); render(); });
  readUrl();
  render();
}

start();
