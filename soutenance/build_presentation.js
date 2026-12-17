// Genere la presentation de soutenance : node build_presentation.js
// (NODE_PATH doit pointer vers le dossier node_modules qui contient pptxgenjs)
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");

const DIR = __dirname;
const CAP = (f) => path.join(DIR, "captures", f);
const OUT = path.join(DIR, "Mini-PaaS-Soutenance.pptx");
const LOGO = path.join(DIR, "logo-um5.png");          // logos decoupes de l'en-tete du master
const LOGO2 = path.join(DIR, "logo-igov.png");

const THEME = {
  name: "Mini-PaaS",
  headFontFace: "Calibri",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "111827", lt1: "FFFFFF", dk2: "1E1B4B", lt2: "F5F6FB",
    accent1: "4F46E5", accent2: "7C3AED", accent3: "16A34A",
    accent4: "F59E0B", accent5: "0EA5E9", accent6: "E11D48",
    hlink: "4F46E5", folHlink: "7C3AED",
  },
};
const HEX = THEME.colors;
const MUTED = "6B7280", LINE = "E5E7EB", SOFT = "EEF2FF";

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";                 // 13.333 x 7.5 pouces
pres.title = "Mini-PaaS - Soutenance";
pres.author = "Ikram El Alt, Ismail Benfakir, Reda Waaziz, Souhail Kezdar";
pres.subject = "Projet Cloud Computing";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;

// ------------------------------------------------------------------ layouts
const FOOT = { x: 0.6, y: 7.0, w: 9, h: 0.3, fontSize: 10, color: C.text2 };
pres.defineSlideMaster({
  title: "CONTENU",
  background: { color: HEX.lt1 },
  objects: [
    { text: { text: "Mini-PaaS · Big Data & Cloud Computing · Master IGOV · FS Rabat", options: { ...FOOT, color: "9CA3AF" } } },
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.45, w: 12.1, h: 0.85,
        fontSize: 34, bold: true, color: C.text1, valign: "middle", align: "left", margin: 0 }, text: "" } },
  ],
  slideNumber: { x: 12.3, y: 7.0, w: 0.5, h: 0.3, fontSize: 10, color: "9CA3AF", align: "right" },
});
pres.defineSlideMaster({
  title: "SOMBRE",
  background: { color: HEX.dk2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 2.3, w: 11.7, h: 1.4,
        fontSize: 54, bold: true, color: C.background1, align: "left", margin: 0 }, text: "" } },
  ],
});

// ------------------------------------------------------------------ helpers
const shadow = () => ({ type: "outer", color: "1E1B4B", opacity: 0.12, blur: 10, offset: 3, angle: 90 });
function card(slide, x, y, w, h, fill = HEX.lt1, name = "carte") {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.12,
    fill: { color: fill }, line: { color: LINE, width: 0.75 }, shadow: shadow(), objectName: name });
}
function badge(slide, x, y, label, fill = HEX.accent1, size = 0.55, fontSize = 18) {
  slide.addShape(pres.shapes.OVAL, { x, y, w: size, h: size, fill: { color: fill }, line: { type: "none" } });
  slide.addText(label, { x, y, w: size, h: size, fontSize, bold: true, color: "FFFFFF",
    align: "center", valign: "middle", margin: 0, isTextBox: true });
}
function txt(slide, text, opt) { slide.addText(text, { isTextBox: true, margin: 0, color: C.text1, ...opt }); }
function speaker(slide, who) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 10.2, y: 6.93, w: 1.95, h: 0.4, rectRadius: 0.2,
    fill: { color: SOFT }, line: { type: "none" } });
  txt(slide, who, { x: 10.2, y: 6.93, w: 1.95, h: 0.4, fontSize: 11, color: C.accent1, bold: true, align: "center", valign: "middle" });
}
function img(slide, file, x, y, w, h, opts = {}) {
  slide.addImage({ path: CAP(file), x, y, w, h, altText: opts.alt || file, ...opts });
  if (opts.frame !== false) slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.06,
    fill: { type: "none" }, line: { color: LINE, width: 1 } });
}
const P = { ismail: "Ismail Benfakir", reda: "Reda Waaziz", ikram: "Ikram El Alt", souhail: "Souhail Kezdar" };

// ================================================================== 1. Titre
pres.addSection({ title: "Introduction" });
let s = pres.addSlide({ masterName: "SOMBRE", sectionTitle: "Introduction" });

badge(s, 0.8, 0.8, "▲", HEX.accent1, 0.8, 26);
txt(s, [
  { text: "Master IGOV · Module Big Data & Cloud Computing", options: { breakLine: true, bold: true, color: "FFFFFF" } },
  { text: "Faculté des Sciences de Rabat · Université Mohammed V", options: { color: "C7D2FE" } },
], { x: 1.8, y: 0.72, w: 5.6, h: 0.96, fontSize: 16, valign: "middle" });
s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 7.75, y: 0.55, w: 4.8, h: 1.35, rectRadius: 0.14, fill: { color: "FFFFFF" }, line: { type: "none" }, objectName: "cadre logos" });
s.addImage({ path: LOGO, x: 8.0, y: 0.68, w: 2.0, h: 1.07, altText: "Logo Université Mohammed V - Faculté des Sciences de Rabat" });
s.addImage({ path: LOGO2, x: 10.35, y: 0.77, w: 1.95, h: 0.92, altText: "Logo Master IGOV" });
s.addText("Mini-PaaS", { placeholder: "title" });
txt(s, "Une plateforme cloud de type Heroku : du code GitHub au site en ligne, en un seul git push",
  { x: 0.8, y: 3.75, w: 11, h: 0.9, fontSize: 24, color: "E0E7FF" });
txt(s, [
  { text: "Réalisé par  ", options: { color: "A5B4FC" } },
  { text: "Ikram El Alt · Ismail Benfakir · Reda Waaziz · Souhail Kezdar", options: { bold: true, color: "FFFFFF" } },
], { x: 0.8, y: 5.4, w: 11.5, h: 0.45, fontSize: 18 });
txt(s, [
  { text: "Encadré par  ", options: { color: "A5B4FC" } },
  { text: "Pr. Sara", options: { bold: true, color: "FFFFFF" } },
  { text: "      Année universitaire 2026-2027", options: { color: "A5B4FC" } },
], { x: 0.8, y: 5.9, w: 11.5, h: 0.45, fontSize: 18 });

s.addNotes("Présentation du groupe (30 s). Annoncer le plan : problématique, conception, démonstration en direct, tests, bilan. " +
  "Ordre de parole : Reda (contexte), Ismail (architecture et technologies), Ikram (fonctionnement en vidéo + démonstration en direct), Souhail (tests et conclusion).");

// ================================================================== 2. Problematique
pres.addSection({ title: "Contexte" });
s = pres.addSlide({ masterName: "CONTENU", sectionTitle: "Contexte" });
s.addText("Problématique : déployer une application reste compliqué", { placeholder: "title" });
const pains = [
  ["Serveur", "Louer une machine, installer le système, Docker, un proxy, un certificat HTTPS"],
  ["Mises à jour", "À chaque modification du code : se connecter, reconstruire, relancer à la main"],
  ["Charge", "Un seul serveur pour toute l'app : s'il tombe ou sature, le site est coupé"],
  ["Visibilité", "Aucune idée de la RAM, du CPU ou du trafic consommés par chaque application"],
];
pains.forEach(([t, d], i) => {
  const y = 1.65 + i * 1.12;
  card(s, 0.6, y, 6.6, 0.95);
  badge(s, 0.85, y + 0.2, String(i + 1), HEX.accent6, 0.55);
  txt(s, t, { x: 1.6, y: y + 0.12, w: 5.4, h: 0.35, fontSize: 18, bold: true });
  txt(s, d, { x: 1.6, y: y + 0.47, w: 5.4, h: 0.4, fontSize: 14, color: MUTED });
});
card(s, 7.7, 1.65, 5.0, 4.31, HEX.dk2);
txt(s, "La question", { x: 8.05, y: 1.95, w: 4.3, h: 0.4, fontSize: 16, color: "A5B4FC", bold: true });
txt(s, "Comment offrir à un développeur un service cloud qui déploie, met à l'échelle et surveille son application automatiquement ?",
  { x: 8.05, y: 2.45, w: 4.3, h: 2.2, fontSize: 22, color: "FFFFFF", bold: true });
txt(s, "Ce que font Heroku, Render ou Azure App Service… mais en version privée, que nous construisons nous-mêmes.",
  { x: 8.05, y: 4.75, w: 4.3, h: 0.95, fontSize: 14, color: "C7D2FE", italic: true });
speaker(s, P.reda);
s.addNotes("Partir d'une situation concrète : un étudiant a codé une app Flask et veut la mettre en ligne. " +
  "Énumérer les 4 difficultés. Conclure sur la question : un PaaS automatise tout cela. Nous avons construit le nôtre.");

// ================================================================== 3. Objectifs
s = pres.addSlide({ masterName: "CONTENU", sectionTitle: "Contexte" });
s.addText("Objectifs du projet", { placeholder: "title" });
const goals = [
  ["Déployer depuis GitHub", "Un lien de dépôt + une branche → l'app est construite et en ligne"],
  ["Langages + base de données", "6 langages · base PostgreSQL, MySQL ou SQL Server en un clic"],
  ["Mettre à l'échelle", "De 1 à 5 instances, réparties automatiquement par un load balancer"],
  ["Automatiser", "Redéploiement à chaque git push grâce à un webhook GitHub signé"],
  ["Superviser", "CPU, RAM et requêtes de chaque application dans Grafana"],
  ["Sécuriser et héberger", "Comptes JWT, HTTPS Let's Encrypt, isolation · hébergé sur Azure"],
];
goals.forEach(([t, d], i) => {
  const col = i % 3, row = Math.floor(i / 3);
  const x = 0.6 + col * 4.1, y = 1.65 + row * 2.45;
  card(s, x, y, 3.85, 2.2, i === 0 ? SOFT : HEX.lt1);
  badge(s, x + 0.3, y + 0.3, String(i + 1), HEX.accent1, 0.6);
  txt(s, t, { x: x + 0.3, y: y + 1.05, w: 3.3, h: 0.4, fontSize: 19, bold: true });
  txt(s, d, { x: x + 0.3, y: y + 1.45, w: 3.3, h: 0.65, fontSize: 14, color: MUTED });
});
speaker(s, P.reda);
s.addNotes("Six objectifs, tous réalisés. Insister sur 'depuis GitHub' (le développeur ne touche pas au serveur) " +
  "et sur la mise à l'échelle horizontale, notion clé du cloud.");

// ================================================================== 4. Concepts
pres.addSection({ title: "Concepts" });
s = pres.addSlide({ masterName: "CONTENU", sectionTitle: "Concepts" });
s.addText("Concepts Cloud mobilisés", { placeholder: "title" });
// pile IaaS / PaaS / SaaS
const stack = [
  ["SaaS", "Le logiciel est fourni : Gmail, Office 365", "E0E7FF", C.accent1],
  ["PaaS", "On donne le code, la plateforme gère le reste : notre Mini-PaaS", HEX.accent1, "FFFFFF"],
  ["IaaS", "On loue une machine virtuelle : notre VM Azure", "C7D2FE", C.accent1],
];
txt(s, "Modèles de service", { x: 0.6, y: 1.5, w: 5.6, h: 0.4, fontSize: 16, bold: true, color: MUTED });
stack.forEach(([t, d, fill, col], i) => {
  const y = 2.0 + i * 1.3;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.6 + i * 0.25, y, w: 5.6 - i * 0.5, h: 1.1, rectRadius: 0.1,
    fill: { color: fill }, line: { type: "none" } });
  txt(s, t, { x: 0.9 + i * 0.25, y: y + 0.1, w: 1.4, h: 0.9, fontSize: 28, bold: true, color: col, valign: "middle" });
  txt(s, d, { x: 2.25 + i * 0.25, y: y + 0.1, w: 3.7 - i * 0.5, h: 0.9, fontSize: 14, color: col, valign: "middle" });
});
txt(s, "Notre PaaS est construit au-dessus d'un IaaS Azure", { x: 0.6, y: 5.95, w: 5.6, h: 0.4, fontSize: 14, italic: true, color: MUTED });
const concepts = [
  ["Conteneurs (Docker)", "Chaque app est isolée, avec ses limites : 256 Mo, 0,5 CPU"],
  ["Reverse proxy", "Traefik reçoit tout le trafic et l'envoie à la bonne app"],
  ["Scalabilité horizontale", "Ajouter des instances plutôt qu'un plus gros serveur"],
  ["Load balancing", "Les requêtes sont réparties entre les instances"],
  ["CI/CD par webhook", "Un push GitHub déclenche le redéploiement"],
  ["Observabilité", "Métriques collectées en continu (pull Prometheus)"],
];
concepts.forEach(([t, d], i) => {
  const y = 1.55 + i * 0.83;
  badge(s, 6.9, y + 0.08, "✓", HEX.accent3, 0.45, 14);
  txt(s, t, { x: 7.55, y, w: 5.2, h: 0.35, fontSize: 17, bold: true });
  txt(s, d, { x: 7.55, y: y + 0.35, w: 5.2, h: 0.35, fontSize: 14, color: MUTED });
});
speaker(s, P.reda);
s.addNotes("Expliquer IaaS/PaaS/SaaS avec la pile : plus on monte, moins l'utilisateur gère. " +
  "Notre projet est un PaaS posé sur un IaaS (VM Azure). Puis citer rapidement les 6 concepts : ils reviennent dans l'architecture.");

// ================================================================== 5. Architecture
pres.addSection({ title: "Conception" });
s = pres.addSlide({ masterName: "CONTENU", sectionTitle: "Conception" });
s.addText("Architecture globale", { placeholder: "title" });
img(s, "schema-architecture.png", 0.6, 1.45, 8.9, 5.0, { alt: "Schéma d'architecture du Mini-PaaS" });
const roles = [
  ["Traefik", "Porte d'entrée HTTPS, routage par sous-domaine, répartition"],
  ["Portail React", "Interface de l'utilisateur (Nginx)"],
  ["API FastAPI", "Comptes JWT, applications, moteur de déploiement"],
  ["Bases de données", "PostgreSQL (plateforme) + base par app : PostgreSQL, MySQL ou SQL Server"],
  ["Supervision", "cAdvisor → Prometheus → Grafana"],
];
roles.forEach(([t, d], i) => {
  const y = 1.5 + i * 0.99;
  txt(s, t, { x: 9.8, y, w: 2.9, h: 0.35, fontSize: 16, bold: true, color: C.accent1 });
  txt(s, d, { x: 9.8, y: y + 0.34, w: 2.9, h: 0.55, fontSize: 13, color: MUTED });
});
speaker(s, P.ismail);
s.addNotes("Tout tourne dans des conteneurs Docker sur une seule VM Azure. Suivre le chemin d'une requête : " +
  "utilisateur → Traefik (HTTPS) → portail ou API ou app. L'API pilote Docker pour créer les conteneurs des apps. " +
  "GitHub envoie les webhooks via Traefik vers l'API. La supervision lit les conteneurs.");

// ================================================================== 7. Technologies
pres.addSection({ title: "Réalisation" });
s = pres.addSlide({ masterName: "CONTENU", sectionTitle: "Réalisation" });
s.addText("Technologies et choix techniques", { placeholder: "title" });
const techs = [
  ["Docker + SDK Python", "Isolation légère, démarrage en secondes", "plutôt que des VM par app"],
  ["Traefik v3", "Découvre les conteneurs seul + Let's Encrypt", "plutôt que Nginx configuré à la main"],
  ["FastAPI + JWT", "API rapide, doc Swagger, auth sans session", "Python comme le moteur"],
  ["React + Nginx", "Portail moderne, servi en statique", "Vite pour le build"],
  ["PostgreSQL · MySQL · SQL Server", "Base de la plateforme + base par app", "créées à la demande"],
  ["Prometheus + Grafana", "Standard du monitoring de conteneurs", "cAdvisor pour les métriques"],
  ["Azure (IaaS)", "VM Ubuntu B2als v2 · crédit étudiant", "≈ 0,04 $ / heure, arrêt auto 23:00"],
  ["GitHub Webhooks", "Déploiement continu à chaque push", "signature HMAC-SHA256"],
];
techs.forEach(([t, d, w], i) => {
  const col = i % 2, row = Math.floor(i / 2);
  const x = 0.6 + col * 6.15, y = 1.5 + row * 1.3;
  card(s, x, y, 5.95, 1.12);
  txt(s, t, { x: x + 0.3, y: y + 0.14, w: 5.4, h: 0.38, fontSize: 18, bold: true, color: C.accent1 });
  txt(s, [{ text: d, options: { color: C.text1 } }, { text: "  ·  " + w, options: { color: MUTED, italic: true } }],
    { x: x + 0.3, y: y + 0.56, w: 5.4, h: 0.42, fontSize: 14 });
});
speaker(s, P.ismail);
s.addNotes("Justifier 2 ou 3 choix clés : Traefik car il lit les labels Docker et crée les routes et certificats tout seul ; " +
  "FastAPI pour rester en Python avec le SDK Docker ; Azure car crédit étudiant de 100 $ et VM éteinte la nuit.");

// ================================================================== 8. Demo
pres.addSection({ title: "Démonstration" });
// ================================================================== 6. Video
s = pres.addSlide({ masterName: "CONTENU", sectionTitle: "Démonstration" });
s.addText("Le parcours d'un déploiement, en 70 secondes", { placeholder: "title" });
const cover = "data:image/png;base64," + fs.readFileSync(CAP("video-couverture.png")).toString("base64");
s.addMedia({ type: "video", path: path.join(DIR, "video", "mini-paas-explication.mp4"),
  x: 0.6, y: 1.45, w: 8.9, h: 5.0, cover });
const flow = ["git push", "Webhook signé", "Clone + détection", "docker build", "Conteneurs", "Traefik HTTPS", "Grafana"];
flow.forEach((f, i) => {
  const y = 1.5 + i * 0.72;
  badge(s, 9.8, y, String(i + 1), i === 0 ? HEX.accent2 : HEX.accent1, 0.48, 15);
  txt(s, f, { x: 10.45, y, w: 2.3, h: 0.48, fontSize: 16, bold: true, valign: "middle" });
});
speaker(s, P.ikram);
s.addNotes("IKRAM (environ 1 min 30). Lancer la vidéo (clic dessus), puis réexpliquer les 7 étapes à droite : " +
  "1) push sur GitHub ; 2) webhook signé HMAC-SHA256, l'API vérifie la signature et la branche ; " +
  "3) le moteur clone, détecte le langage, construit l'image ; 4) Traefik sert l'app en HTTPS et répartit la charge ; " +
  "5) Grafana affiche les métriques. Transition : « Maintenant, je vous montre la même chose en vrai, sur notre plateforme en ligne. »");

s = pres.addSlide({ masterName: "CONTENU", sectionTitle: "Démonstration" });
s.background = { color: HEX.dk2 };
s.addText([{ text: "Démonstration en direct", options: { color: "FFFFFF" } }], { placeholder: "title" });
img(s, "02-tableau-de-bord.png", 6.6, 1.55, 6.1, 3.81, { alt: "Tableau de bord du portail", frame: false });
img(s, "06-grafana.png", 8.3, 4.1, 4.4, 2.75, { alt: "Tableau de bord Grafana", frame: false });
const demo = [
  "Portail : déployer une app depuis GitHub",
  "Ouvrir le site en HTTPS, passer à 2 instances",
  "git push → redéploiement automatique",
  "Grafana : CPU, RAM et requêtes de l'app",
  "Azure : la VM qui héberge tout (IaaS)",
  "Base de données : ajoutée à l'app en un clic",
];
demo.forEach((d, i) => {
  const y = 1.6 + i * 0.82;
  badge(s, 0.6, y, String(i + 1), HEX.accent1, 0.52, 17);
  txt(s, d, { x: 1.3, y, w: 5.0, h: 0.52, fontSize: 18, color: "FFFFFF", valign: "middle" });
});
txt(s, "paas · grafana · db  .minipaas-igov.tech", { x: 0.6, y: 6.55, w: 6, h: 0.4, fontSize: 14, color: "A5B4FC" });
speaker(s, P.ikram);
s.addNotes("IKRAM (4 min max, rapide). Onglets ouverts dans cet ordre AVANT la soutenance : " +
  "1) portail https://paas.minipaas-igov.tech (déjà connecté) ; 2) GitHub (fichier à modifier) ; " +
  "3) Grafana https://grafana.minipaas-igov.tech (déjà connecté, filtre sur l'app) ; 4) portail Azure, page de la VM paas-vm ; " +
  "5) Adminer https://db.minipaas-igov.tech (déjà connecté, table apps). " +
  "Phrases clés : portail = le PaaS ; site = l'app du client en HTTPS ; Grafana = supervision ; Azure = l'IaaS sous notre PaaS ; base = choisir le moteur (détecté dans le code), la plateforme crée la base et redéploie l'app ; Adminer montre la table apps. " +
  "Si Internet ne marche pas : partage de connexion 4G, sinon slides cachées en fin de présentation. Puis passer la parole à Souhail pour les tests.");

// ================================================================== 9. Tests performance
pres.addSection({ title: "Tests" });
s = pres.addSlide({ masterName: "CONTENU", sectionTitle: "Tests" });
s.addText("Tests de performance : la mise à l'échelle fonctionne", { placeholder: "title" });
const chartBase = (title) => ({
  x: 0, y: 0, w: 0, h: 0, showTitle: true, title, titleFontSize: 16, titleColor: HEX.dk1, titleFontFace: "+mn-lt",
  showValue: true, dataLabelPosition: "outEnd", dataLabelFontSize: 14, dataLabelColor: HEX.dk1, dataLabelFontFace: "+mn-lt",
  catAxisLabelColor: MUTED, valAxisLabelColor: MUTED, catAxisLabelFontSize: 13, valAxisLabelFontSize: 11,
  catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt",
  valGridLine: { color: "E5E7EB", size: 0.5 }, catGridLine: { style: "none" }, showLegend: false, barGapWidthPct: 60,
});
s.addChart(pres.charts.BAR, [{ name: "Débit", labels: ["1 instance", "2 instances", "3 instances"], values: [1662, 2419, 2866] }],
  { ...chartBase("Débit (requêtes / seconde)"), x: 0.6, y: 1.5, w: 4.6, h: 4.3, chartColors: [HEX.accent1], valAxisHidden: true });
s.addChart(pres.charts.BAR, [{ name: "p95", labels: ["1 instance", "2 instances", "3 instances"], values: [69, 50, 37] }],
  { ...chartBase("Latence p95 (ms)"), x: 5.4, y: 1.5, w: 4.0, h: 4.3, chartColors: [HEX.accent2], valAxisHidden: true });
card(s, 9.75, 1.5, 2.95, 1.9, SOFT);
txt(s, "+72 %", { x: 9.95, y: 1.65, w: 2.6, h: 0.8, fontSize: 44, bold: true, color: C.accent1 });
txt(s, "de débit avec 3 instances", { x: 9.95, y: 2.5, w: 2.6, h: 0.7, fontSize: 14, color: MUTED });
card(s, 9.75, 3.6, 2.95, 1.9, SOFT);
txt(s, "0", { x: 9.95, y: 3.75, w: 2.6, h: 0.8, fontSize: 44, bold: true, color: C.accent3 });
txt(s, "erreur sur 139 012 requêtes", { x: 9.95, y: 4.6, w: 2.6, h: 0.7, fontSize: 14, color: MUTED });
txt(s, "Protocole : 32 clients simultanés pendant 20 s sur l'app node-demo · chaque instance limitée à 256 Mo et 0,5 CPU",
  { x: 0.6, y: 6.05, w: 12, h: 0.4, fontSize: 13, color: MUTED, italic: true });
speaker(s, P.souhail);
s.addNotes("Même charge, on change seulement le nombre d'instances. Le débit monte de 1 662 à 2 866 req/s (+72 %) " +
  "et la latence p95 baisse de 69 à 37 ms. Le gain n'est pas linéaire : Traefik et la machine de test deviennent la limite. " +
  "Script reproductible : soutenance/tests/loadtest.py.");

// ================================================================== 10. Resilience + securite
s = pres.addSlide({ masterName: "CONTENU", sectionTitle: "Tests" });
s.addText("Tests de résilience et de sécurité", { placeholder: "title" });
card(s, 0.6, 1.5, 5.8, 4.95);
txt(s, "Panne d'une instance en pleine charge", { x: 0.9, y: 1.7, w: 5.3, h: 0.4, fontSize: 19, bold: true });
txt(s, "2 instances · 16 clients · arrêt brutal de l'instance 1 à T+10 s", { x: 0.9, y: 2.1, w: 5.3, h: 0.35, fontSize: 13, color: MUTED });
s.addTable([
  [{ text: "", options: { fill: { color: "F9FAFB" } } },
   { text: "Erreurs", options: { bold: true, fill: { color: "F9FAFB" } } },
   { text: "Service", options: { bold: true, fill: { color: "F9FAFB" } } }],
  ["Sans relance", { text: "104", options: { color: HEX.accent6, bold: true } }, "continue sur l'instance 2"],
  ["Avec retry Traefik", { text: "19", options: { color: HEX.accent3, bold: true } }, "continue sur l'instance 2"],
], { x: 0.9, y: 2.65, w: 5.25, colW: [1.9, 1.05, 2.3], fontSize: 14, fontFace: "Calibri", color: HEX.dk1,
  border: { type: "solid", color: LINE, pt: 0.75 }, rowH: 0.5 });
txt(s, "−82 %", { x: 0.9, y: 4.5, w: 2.4, h: 0.8, fontSize: 40, bold: true, color: C.accent3 });
txt(s, "d'erreurs grâce à la relance automatique · le site ne s'arrête jamais", { x: 3.0, y: 4.55, w: 3.2, h: 0.75, fontSize: 14, color: MUTED });
txt(s, "Reste ~4 s de requêtes ralenties : piste d'amélioration (health checks)", { x: 0.9, y: 5.55, w: 5.3, h: 0.6, fontSize: 13, italic: true, color: MUTED });

card(s, 6.75, 1.5, 5.95, 4.95);
txt(s, "Sécurité, testée depuis Internet", { x: 7.05, y: 1.7, w: 5.4, h: 0.4, fontSize: 19, bold: true });
const sec = [
  ["Seuls les ports 22, 80, 443 sont ouverts", "base, Prometheus, Docker : fermés"],
  ["HTTP → HTTPS (301), certificat valide", "Let's Encrypt automatique"],
  ["API sans token ou faux JWT → 401", "chaque utilisateur ne voit que ses apps"],
  ["Webhook mal signé → 401", "HMAC-SHA256 avec secret par app"],
  ["Outils d'admin non exposés", "dashboard Traefik, Prometheus"],
];
sec.forEach(([t, d], i) => {
  const y = 2.25 + i * 0.82;
  badge(s, 7.05, y + 0.05, "✓", HEX.accent3, 0.42, 13);
  txt(s, t, { x: 7.65, y, w: 4.9, h: 0.33, fontSize: 15, bold: true });
  txt(s, d, { x: 7.65, y: y + 0.33, w: 4.9, h: 0.33, fontSize: 13, color: MUTED });
});
speaker(s, P.souhail);
s.addNotes("Résilience : grâce au load balancing, le site reste en ligne quand une instance tombe. " +
  "Nous avons ajouté la relance automatique (middleware retry de Traefik) : 104 → 19 erreurs. " +
  "Sécurité : tests réalisés depuis l'extérieur sur la VM Azure, tous conformes.");

// ================================================================== 11. Difficultes et limites
pres.addSection({ title: "Bilan" });
s = pres.addSlide({ masterName: "CONTENU", sectionTitle: "Bilan" });
s.addText("Difficultés rencontrées et limites", { placeholder: "title" });
txt(s, "Difficultés réelles → solutions", { x: 0.6, y: 1.45, w: 6, h: 0.45, fontSize: 20, bold: true, color: C.accent4 });
const diffs = [
  ["Azure for Students", "VM refusée dans presque toutes les régions → seule Austria East disponible"],
  ["Adresse sslip.io bloquée", "Certains réseaux la filtraient → domaine minipaas‑igov.tech acheté avec le GitHub Student Pack"],
  ["App réelle avec SQL Server", "L'app Spring d'un collègue cherchait sa base sur localhost → base au choix (PostgreSQL, MySQL, SQL Server) détectée dans le code"],
  ["Coupure pendant un redéploiement", "104 requêtes en erreur quand une instance s'arrête → relance automatique Traefik : 19"],
  ["Compatibilité Docker 29", "Traefik refusait la nouvelle API Docker → passage à Traefik v3.6"],
];
diffs.forEach(([t, d], i) => {
  const y = 1.95 + i * 0.9;
  txt(s, t, { x: 0.6, y, w: 5.9, h: 0.32, fontSize: 16, bold: true });
  txt(s, d, { x: 0.6, y: y + 0.31, w: 5.9, h: 0.55, fontSize: 13, color: MUTED, valign: "top" });
});
card(s, 6.9, 1.45, 5.8, 4.95, "FFF7ED");
txt(s, "Limites actuelles", { x: 7.2, y: 1.65, w: 5.2, h: 0.45, fontSize: 20, bold: true, color: "B45309" });
const lims = [
  "Une seule VM : si elle s'arrête, toute la plateforme s'arrête",
  "L'API a un accès complet à Docker (docker.sock)",
  "Un seul serveur par moteur de base (pas de réplication)",
  "Pas de sauvegarde automatique de la base de données",
  "Mise à l'échelle manuelle (pas d'autoscaling)",
];
lims.forEach((l, i) => {
  const y = 2.3 + i * 0.78;
  badge(s, 7.2, y + 0.04, "!", HEX.accent4, 0.42, 15);
  txt(s, l, { x: 7.8, y, w: 4.7, h: 0.55, fontSize: 15, valign: "middle" });
});
speaker(s, P.souhail);
s.addNotes("Difficultés = vrais cas vécus. 1) Azure for Students : la VM n'était disponible qu'en Austria East. " +
  "2) L'adresse gratuite <ip>.sslip.io était bloquée sur certains réseaux (wifi, antivirus) : nous avons acheté le domaine minipaas-igov.tech, " +
  "gratuit 1 an avec le GitHub Student Pack, avec un DNS * vers la VM ; chaque app a son sous-domaine. " +
  "3) Un collègue a déployé une vraie app Spring Batch qui utilise SQL Server : elle plantait car elle cherchait la base sur localhost. " +
  "Nous avons ajouté la base de données par app : la plateforme détecte le moteur dans le code, crée la base et l'utilisateur, injecte les variables et redéploie. " +
  "4) Pendant un redéploiement, des visiteurs recevaient des erreurs : la relance automatique de Traefik a réduit les erreurs de 104 à 19. " +
  "Limites : être honnête, elles montrent qu'on comprend ce qui manque pour la production. " +
  "La plus importante : un seul point de défaillance (une VM). Une vraie plateforme utiliserait un cluster (Kubernetes).");

// ================================================================== 12. Conclusion
s = pres.addSlide({ masterName: "CONTENU", sectionTitle: "Bilan" });
s.addText("Conclusion et perspectives", { placeholder: "title" });
card(s, 0.6, 1.5, 5.9, 4.9, SOFT);
txt(s, "Ce que nous avons réalisé", { x: 0.9, y: 1.7, w: 5.3, h: 0.45, fontSize: 20, bold: true, color: C.accent1 });
const done = [
  "Un PaaS en ligne sur Azure : minipaas-igov.tech (HTTPS)",
  "6 langages + base au choix : PostgreSQL, MySQL, SQL Server",
  "Scalabilité horizontale et load balancing mesurés",
  "Déploiement continu par webhook signé",
  "Supervision complète par application",
];
done.forEach((d, i) => {
  const y = 2.35 + i * 0.75;
  badge(s, 0.9, y + 0.04, "✓", HEX.accent3, 0.42, 13);
  txt(s, d, { x: 1.5, y, w: 4.8, h: 0.5, fontSize: 16, valign: "middle" });
});
txt(s, "Perspectives", { x: 7.0, y: 1.6, w: 5.6, h: 0.45, fontSize: 20, bold: true, color: C.accent2 });
const next = [
  ["Kubernetes", "plusieurs machines, plus de point unique de panne"],
  ["Autoscaling", "ajouter des instances selon le CPU mesuré"],
  ["Plus de services à la demande", "Redis, stockage de fichiers, files de messages"],
  ["Health checks + sauvegardes", "zéro interruption pendant les pannes, base protégée"],
];
next.forEach(([t, d], i) => {
  const y = 2.2 + i * 1.02;
  badge(s, 7.0, y, String(i + 1), HEX.accent2, 0.5, 16);
  txt(s, t, { x: 7.7, y: y - 0.04, w: 5.0, h: 0.36, fontSize: 17, bold: true });
  txt(s, d, { x: 7.7, y: y + 0.32, w: 5.0, h: 0.36, fontSize: 14, color: MUTED });
});
speaker(s, P.souhail);
s.addNotes("Rappeler la question de départ et y répondre : oui, la plateforme déploie, met à l'échelle et supervise automatiquement. " +
  "Ce projet nous a fait pratiquer IaaS, PaaS, conteneurs, réseau, sécurité et observabilité. Ouvrir sur Kubernetes.");

// ================================================================== 13. Merci
s = pres.addSlide({ masterName: "SOMBRE", sectionTitle: "Bilan" });
badge(s, 0.8, 0.8, "▲", HEX.accent1, 0.8, 26);
s.addText("Merci de votre attention", { placeholder: "title" });
txt(s, "Questions ?", { x: 0.8, y: 3.7, w: 11, h: 0.7, fontSize: 30, color: "A5B4FC" });
txt(s, [
  { text: "Plateforme en ligne sur Azure : ", options: { color: "A5B4FC" } },
  { text: "https://paas.minipaas-igov.tech", options: { color: "FFFFFF", bold: true, hyperlink: { url: "https://paas.minipaas-igov.tech" } } },
], { x: 0.8, y: 5.0, w: 11, h: 0.4, fontSize: 16 });
txt(s, "Références : documentation Docker, Traefik, FastAPI, Prometheus, Grafana, Microsoft Azure ; NIST SP 800-145 (définition du cloud computing)",
  { x: 0.8, y: 5.6, w: 11.5, h: 0.6, fontSize: 13, color: "C7D2FE" });
s.addNotes("Toute l'équipe répond aux questions, chacun sur sa partie.");

// ================================================================== Annexes (masquees)
pres.addSection({ title: "Annexes" });
s = pres.addSlide({ masterName: "CONTENU", sectionTitle: "Annexes" });
s.hidden = true;
s.addText("Annexe : le portail (plan B si pas d'Internet)", { placeholder: "title" });
img(s, "03-nouvelle-app.png", 0.6, 1.45, 4.6, 5.4, { alt: "Formulaire nouvelle application", sizing: { type: "cover", w: 4.6, h: 5.4 } });
img(s, "04-detail-app.png", 5.45, 1.45, 7.25, 5.4, { alt: "Page de détail d'une application", sizing: { type: "cover", w: 7.25, h: 5.4 } });
s.addNotes("Diapositive masquée : à montrer seulement si la démonstration en direct est impossible.");

s = pres.addSlide({ masterName: "CONTENU", sectionTitle: "Annexes" });
s.hidden = true;
s.addText("Annexe : supervision Grafana pendant les tests", { placeholder: "title" });
img(s, "06-grafana.png", 1.55, 1.45, 10.2, 5.4, { alt: "Grafana pendant le test de charge", sizing: { type: "cover", w: 10.2, h: 5.4 } });
s.addNotes("Diapositive masquée : le pic de 1 960 req/s correspond au test de charge.");

// ------------------------------------------------------------------ ecriture
(async () => {
  await pres.writeFile({ fileName: OUT });
  const { applyTheme } = require(process.env.PPTX_SKILL + "/scripts/apply_theme.js");
  await applyTheme(OUT, THEME);
  console.log("OK", OUT);
})();
