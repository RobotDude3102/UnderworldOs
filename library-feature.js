const folderInput = document.getElementById("folder-input");
const gameGrid = document.getElementById("game-grid");
const emptyState = document.getElementById("empty-state");
const scanStatus = document.getElementById("scan-status");
const objectUrls = new Set();

const gameExtensions = new Set([
  "html", "htm", "exe", "app", "gba", "gbc", "gb", "nes", "sfc", "smc",
  "nds", "3ds", "iso", "rom",
]);
const imageExtensions = new Set(["png", "jpg", "jpeg", "webp", "gif", "avif"]);
const audioExtensions = new Set(["mp3", "ogg", "wav", "m4a", "aac", "flac"]);
const coverName = /cover|box.?art|artwork|poster|thumbnail|thumb/i;
const musicName = /main.?menu|menu|title|theme|bgm/i;
const htmlEntryRank = new Map([["index.html", 0], ["index.htm", 1], ["game.html", 2], ["game.htm", 3], ["main.html", 4]]);

function getExtension(fileName) {
  return fileName.split(".").pop().toLowerCase();
}

function makeObjectUrl(file) {
  const url = URL.createObjectURL(file);
  objectUrls.add(url);
  return url;
}

function clearLibrary() {
  for (const url of objectUrls) URL.revokeObjectURL(url);
  objectUrls.clear();
  for (const card of gameGrid.querySelectorAll(".game-card")) card.remove();
}

function makeGameGroups(files) {
  const groups = new Map();
  const firstPath = files[0]?.webkitRelativePath || files[0]?.name || "";
  const selectedFolder = firstPath.split("/")[0] || "Selected folder";
  const entries = files.map((file) => {
    const relativePath = file.webkitRelativePath || file.name;
    const pathParts = relativePath.split("/");
    if (pathParts.length > 1) pathParts.shift();
    const fileName = pathParts[pathParts.length - 1] || file.name;
    return { file, pathParts, fileName, extension: getExtension(fileName) };
  });

  for (const entry of entries) {
    if (!gameExtensions.has(entry.extension)) continue;
    const groupFolder = entry.pathParts.length > 1 ? entry.pathParts[0] : "";
    const groupKey = groupFolder || selectedFolder;
    const game = groups.get(groupKey) || {
      name: groupFolder || selectedFolder,
      folder: groupFolder,
      hasRootGameFile: false,
      games: [],
      images: [],
      audio: [],
    };
    game.games.push({ file: entry.file, fileName: entry.fileName, extension: entry.extension });
    game.hasRootGameFile ||= entry.pathParts.length === 1;
    groups.set(groupKey, game);
  }

  for (const entry of entries) {
    if (!imageExtensions.has(entry.extension) && !audioExtensions.has(entry.extension)) continue;
    const groupFolder = entry.pathParts.length > 1 ? entry.pathParts[0] : "";
    const game = groups.get(groupFolder || selectedFolder)
      || [...groups.values()].find((candidate) => candidate.hasRootGameFile);
    if (!game) continue;

    if (imageExtensions.has(entry.extension)) game.images.push({ file: entry.file, fileName: entry.fileName });
    if (audioExtensions.has(entry.extension)) game.audio.push({ file: entry.file, fileName: entry.fileName });
  }

  return [...groups.values()].filter((game) => game.games.length > 0);
}

function chooseCover(images) {
  return images.find(({ fileName }) => coverName.test(fileName)) || images[0];
}

function chooseMenuMusic(audio) {
  return audio.find(({ fileName }) => musicName.test(fileName));
}

function getPlayableEntry(game) {
  const htmlGames = game.games
    .filter(({ extension }) => extension === "html" || extension === "htm")
    .sort((left, right) => {
      const leftRank = htmlEntryRank.get(left.fileName.toLowerCase()) ?? 10;
      const rightRank = htmlEntryRank.get(right.fileName.toLowerCase()) ?? 10;
      return leftRank - rightRank;
    });
  return htmlGames[0];
}

function createTextElement(tagName, className, text) {
  const element = document.createElement(tagName);
  element.className = className;
  element.textContent = text;
  return element;
}

function renderGame(game) {
  const card = document.createElement("article");
  card.className = "game-card";
  const cover = chooseCover(game.images);
  const music = chooseMenuMusic(game.audio);
  const playableEntry = getPlayableEntry(game);
  const detectedTypes = [...new Set(game.games.map(({ extension }) => extension.toUpperCase()))].join(", ");

  if (cover) {
    const image = document.createElement("img");
    image.className = "game-cover";
    image.src = makeObjectUrl(cover.file);
    image.alt = `${game.name} cover art`;
    card.append(image);
  } else {
    card.append(createTextElement("div", "cover-placeholder", game.name.slice(0, 1).toUpperCase()));
  }

  const info = document.createElement("div");
  info.className = "game-info";
  info.append(createTextElement("h2", "", game.name));
  info.append(createTextElement("p", "game-path", `${detectedTypes} game file${game.games.length === 1 ? "" : "s"}`));

  const actions = document.createElement("div");
  actions.className = "game-actions";
  const launch = document.createElement("button");
  launch.className = "launch-button";
  launch.type = "button";
  launch.textContent = playableEntry ? "Launch game" : "Not launchable";
  launch.disabled = !playableEntry;
  if (playableEntry) {
    launch.addEventListener("click", () => {
      window.open(makeObjectUrl(playableEntry.file), "_blank", "noopener");
    });
  }
  actions.append(launch);
  info.append(actions);

  const mediaDetails = [];
  if (cover) mediaDetails.push(`Cover: ${cover.fileName}`);
  if (music) mediaDetails.push(`Menu music: ${music.fileName}`);
  if (mediaDetails.length) info.append(createTextElement("p", "media-note", mediaDetails.join(" · ")));

  if (music) {
    const audio = document.createElement("audio");
    audio.className = "audio-preview";
    audio.controls = true;
    audio.preload = "none";
    audio.src = makeObjectUrl(music.file);
    audio.setAttribute("aria-label", `Preview menu music for ${game.name}`);
    info.append(audio);
  }

  card.append(info);
  gameGrid.append(card);
}

folderInput.addEventListener("change", () => {
  clearLibrary();
  const games = makeGameGroups([...folderInput.files]);
  emptyState.hidden = games.length > 0;

  if (games.length === 0) {
    scanStatus.textContent = "No supported game files were found in that folder.";
    return;
  }

  games.sort((left, right) => left.name.localeCompare(right.name));
  games.forEach(renderGame);
  scanStatus.textContent = `Found ${games.length} game${games.length === 1 ? "" : "s"}. Cover art and named menu-music files are shown when detected.`;
});
