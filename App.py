import base64
import json
import os
from pathlib import Path
import sys
import webbrowser

SONG_MAP = {
    "1": ("Golden", "Huntr/x", "Golden - KPop Demon Hunters.ogg"),
    "2": ("Golden", "BABYMONSTER", "Golden - BABYMONSTER VER.ogg"),
    "3": ("We Go Up", "BABYMONSTER", "We Go Up.ogg"),
    "4": ("Wild", "BABYMONSTER", "Wild.ogg"),
    "5": ("Music Mix", "Huntr/x & BABYMONSTER", "Mix.ogg"),
    "6": ("Champion", "BLACKPINK", "Champion.ogg"),
    "7": ("Dream", "BABYMONSTER", "Dream.ogg"),
    "8": ("Sugar Honey Ice Tea", "BABYMONSTER", "Sugar Honey Ice Tea.ogg"),
}

PAGE = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
  <title>Tetris</title>
  <style>
    * { box-sizing: border-box; }
    body {
      margin: 0;
      min-height: 100dvh;
      display: grid;
      place-items: center;
      background: #0d1220;
      color: #eef3ff;
      font-family: system-ui, -apple-system, sans-serif;
      padding: 10px;
    }
    .wrap {
      width: 100%;
      max-width: 760px;
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 8px;
    }
    .hud {
      width: 100%;
      max-width: min(94vw, calc(77dvh * (500 / 620)));
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
      background: #1a2342;
      border: 1px solid #35477d;
      border-radius: 10px;
      padding: 9px 13px;
      font-size: 13px;
    }
    #title {
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
      min-width: 0;
    }
    .hud > div:last-child {
      white-space: nowrap;
      flex-shrink: 0;
    }
    canvas {
      background: #131933;
      border: 3px solid #3f58a8;
      border-radius: 10px;
      width: min(94vw, calc(77dvh * (500 / 620)));
      height: auto;
      aspect-ratio: 500 / 620;
      touch-action: none;
    }
    .controls {
      display: flex;
      gap: 8px;
      align-items: center;
      flex-wrap: wrap;
      justify-content: center;
    }
    button, select {
      background: #1f2b52;
      color: #eef3ff;
      border: 1px solid #4d67b8;
      border-radius: 6px;
      padding: 7px 11px;
      cursor: pointer;
      font-size: 13px;
      min-height: 36px;
    }
    .hint { font-size: 12px; color: #b8c6eb; text-align: center; }
    @media (max-width: 560px) {
      .hud {
        max-width: min(96vw, calc(71dvh * (500 / 620)));
        font-size: 12px;
        padding: 8px 10px;
      }
      canvas {
        width: min(96vw, calc(71dvh * (500 / 620)));
      }
      .controls {
        width: 100%;
        max-width: 96vw;
      }
      button, select {
        flex: 1 1 auto;
        min-height: 40px;
      }
    }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="hud">
      <div id="title"></div>
      <div>Score: <strong id="score">0</strong> | Best: <strong id="best">0</strong></div>
    </div>
    <canvas id="game" width="500" height="620"></canvas>
    <div class="controls">
      <select id="songSelect"></select>
      <audio id="audio" autoplay loop playsinline></audio>
      <button id="toggleAudio">Play/Mute Audio</button>
      <button id="restart">Restart</button>
    </div>
    <div class="hint">Left/Right: move | Up: rotate | Down: soft drop | Touch: swipe or tap side/top to steer.</div>
  </div>
  <script>
    const FACTS = __FACTS__;
    const PACKED_B64 = "__PACKED__";
    const packedBytes = Uint8Array.from(atob(PACKED_B64), c => c.charCodeAt(0));
    const packedConfig = JSON.parse(new TextDecoder().decode(packedBytes));

    const PREFS_KEY = "tetris_prefs_v1";
    const BEST_KEY = "tetris_best_v1";

    function readStorage(key) {
      try { return localStorage.getItem(key); } catch { return null; }
    }
    function writeStorage(key, val) {
      try { localStorage.setItem(key, val); } catch {}
    }

    function loadPrefs() {
      try {
        const raw = readStorage(PREFS_KEY);
        return raw ? JSON.parse(raw) : null;
      } catch {
        return null;
      }
    }

    function savePrefs() {
      writeStorage(PREFS_KEY, JSON.stringify({ songFile: songInfo.file }));
    }

    function loadBest() {
      const n = Number(readStorage(BEST_KEY));
      return Number.isFinite(n) && n >= 0 ? Math.floor(n) : 0;
    }

    function saveBest(val) {
      writeStorage(BEST_KEY, String(val));
    }

    const savedPrefs = loadPrefs();
    const isFirstOpen = !savedPrefs;
    const prefs = savedPrefs || {};

    let songInfo =
      packedConfig.songs.find(s => s.file === prefs.songFile) ||
      packedConfig.songs.find(s => s.file === FACTS.music_file) ||
      packedConfig.songs[0];

    const audio = document.getElementById("audio");
    audio.volume = 0.5;
    audio.autoplay = true;
    audio.loop = true;

    function syncTitle() {
      const t = `Tetris: Classic Mode | OST: ${songInfo.name} by ${songInfo.artist}`;
      document.title = t;
      document.getElementById("title").textContent = t;
    }

    let autoplayBlocked = false;
    let audioUnlocked = false;

    function syncAudioButton() {
      const btn = document.getElementById("toggleAudio");
      if (!audio.src) {
        btn.textContent = "Audio Unavailable";
        return;
      }
      if (audio.paused) {
        btn.textContent = autoplayBlocked ? "Click to Play Audio" : "Play Audio";
      } else {
        btn.textContent = audio.muted ? "Unmute Audio" : "Mute Audio";
      }
    }

    async function attemptPlay({ allowMutedFallback = false } = {}) {
      try {
        audio.muted = false;
        await audio.play();
        autoplayBlocked = false;
        audioUnlocked = true;
        syncAudioButton();
        return true;
      } catch {
        if (allowMutedFallback) {
          try {
            audio.muted = true;
            await audio.play();
            autoplayBlocked = true;
            syncAudioButton();
            return true;
          } catch {}
        }
        autoplayBlocked = true;
        syncAudioButton();
        return false;
      }
    }

    function applyMusic(shouldPlay = true) {
      const target = songInfo.file;
      const srcChanged = audio.getAttribute("src") !== target;

      if (srcChanged) {
        audio.pause();
        audio.removeAttribute("src");
        audio.load();
        audio.src = target;
        audio.load();
      }

      if (!shouldPlay) {
        syncAudioButton();
        return;
      }

      const onReady = () => {
        attemptPlay({ allowMutedFallback: !audioUnlocked });
      };

      audio.addEventListener("canplay", onReady, { once: true });
      attemptPlay({ allowMutedFallback: !audioUnlocked });
    }

    audio.addEventListener("playing", () => {
      autoplayBlocked = false;
      syncAudioButton();
    });

    audio.addEventListener("error", () => {
      autoplayBlocked = true;
      syncAudioButton();
    });

    const songSelect = document.getElementById("songSelect");
    packedConfig.songs.forEach(s => {
      const opt = document.createElement("option");
      opt.value = s.file;
      opt.textContent = `${s.name} (${s.artist})`;
      if (s.file === songInfo.file) opt.selected = true;
      songSelect.appendChild(opt);
    });

    const canvas = document.getElementById("game");
    const ctx = canvas.getContext("2d");

    const COLS = 10;
    const ROWS = 20;
    const CELL = 30;
    const BOARD_X = 10;
    const BOARD_Y = 10;

    const COLORS = {
      bg: "#1b2447",
      panel: "#2d3b73",
      empty: "#12172e",
      text: "#ffffff",
      pieces: [
        "#00bcd4", // I
        "#fdd835", // O
        "#ab47bc", // T
        "#66bb6a", // S
        "#ef5350", // Z
        "#42a5f5", // J
        "#ff9800", // L
      ],
    };

    const SHAPES = [
      [[1, 1, 1, 1]],
      [[1, 1], [1, 1]],
      [[0, 1, 0], [1, 1, 1]],
      [[0, 1, 1], [1, 1, 0]],
      [[1, 1, 0], [0, 1, 1]],
      [[1, 0, 0], [1, 1, 1]],
      [[0, 0, 1], [1, 1, 1]],
    ];

    function rotateMatrix(mat) {
      const rows = mat.length;
      const cols = mat[0].length;
      const out = Array.from({ length: cols }, () => Array(rows).fill(0));
      for (let r = 0; r < rows; r++) {
        for (let c = 0; c < cols; c++) {
          out[c][rows - 1 - r] = mat[r][c];
        }
      }
      return out;
    }

    let grid, current, nextPiece, score, best, gameOver, dropTimer, bag;

    function refillBag() {
      bag = [0, 1, 2, 3, 4, 5, 6];
      for (let i = bag.length - 1; i > 0; i--) {
        const j = Math.floor(Math.random() * (i + 1));
        [bag[i], bag[j]] = [bag[j], bag[i]];
      }
    }

    function makePiece() {
      if (!bag || bag.length === 0) refillBag();
      const id = bag.pop();
      const shape = SHAPES[id].map(row => [...row]);
      return {
        id,
        shape,
        row: 0,
        col: Math.floor((COLS - shape[0].length) / 2),
      };
    }

    function syncHud() {
      document.getElementById("score").textContent = String(score);
      document.getElementById("best").textContent = String(best);
    }

    function resetGame() {
      grid = Array.from({ length: ROWS }, () => Array(COLS).fill(-1));
      refillBag();
      current = makePiece();
      nextPiece = makePiece();
      score = 0;
      best = loadBest();
      gameOver = false;
      dropTimer = 0;
      syncHud();
    }

    function collides(piece, dRow, dCol, shapeOverride = null) {
      const shape = shapeOverride || piece.shape;
      for (let r = 0; r < shape.length; r++) {
        for (let c = 0; c < shape[r].length; c++) {
          if (!shape[r][c]) continue;
          const nr = piece.row + r + dRow;
          const nc = piece.col + c + dCol;
          if (nc < 0 || nc >= COLS || nr >= ROWS) return true;
          if (nr >= 0 && grid[nr][nc] !== -1) return true;
        }
      }
      return false;
    }

    function lockPiece() {
      for (let r = 0; r < current.shape.length; r++) {
        for (let c = 0; c < current.shape[r].length; c++) {
          if (!current.shape[r][c]) continue;
          const nr = current.row + r;
          const nc = current.col + c;
          if (nr >= 0) grid[nr][nc] = current.id;
        }
      }
      let cleared = 0;
      for (let r = ROWS - 1; r >= 0; r--) {
        if (grid[r].every(cell => cell !== -1)) {
          grid.splice(r, 1);
          grid.unshift(Array(COLS).fill(-1));
          cleared += 1;
          r += 1;
        }
      }
      if (cleared > 0) {
        const lineScores = [0, 100, 300, 500, 800];
        score += lineScores[cleared] || cleared * 200;
        if (score > best) {
          best = score;
          saveBest(best);
        }
        syncHud();
      }
      current = nextPiece;
      nextPiece = makePiece();
      if (collides(current, 0, 0)) {
        gameOver = true;
      }
    }

    function moveHorizontal(delta) {
      if (gameOver) return;
      if (!collides(current, 0, delta)) current.col += delta;
    }

    function rotateCurrent() {
      if (gameOver) return;
      const rotated = rotateMatrix(current.shape);
      if (!collides(current, 0, 0, rotated)) {
        current.shape = rotated;
      }
    }

    function stepDown(addSoftScore = false) {
      if (gameOver) return;
      if (!collides(current, 1, 0)) {
        current.row += 1;
        if (addSoftScore) {
          score += 1;
          if (score > best) {
            best = score;
            saveBest(best);
          }
          syncHud();
        }
      } else {
        lockPiece();
      }
    }

    function drawCell(x, y, size, color) {
      ctx.fillStyle = color;
      ctx.fillRect(x + 1, y + 1, size - 2, size - 2);
    }

    function draw() {
      ctx.fillStyle = COLORS.bg;
      ctx.fillRect(0, 0, canvas.width, canvas.height);

      ctx.fillStyle = COLORS.empty;
      ctx.fillRect(BOARD_X, BOARD_Y, COLS * CELL, ROWS * CELL);

      for (let r = 0; r < ROWS; r++) {
        for (let c = 0; c < COLS; c++) {
          const id = grid[r][c];
          if (id !== -1) {
            drawCell(BOARD_X + c * CELL, BOARD_Y + r * CELL, CELL, COLORS.pieces[id]);
          }
        }
      }

      if (!gameOver) {
        for (let r = 0; r < current.shape.length; r++) {
          for (let c = 0; c < current.shape[r].length; c++) {
            if (!current.shape[r][c]) continue;
            const nr = current.row + r;
            if (nr >= 0) {
              drawCell(
                BOARD_X + (current.col + c) * CELL,
                BOARD_Y + nr * CELL,
                CELL,
                COLORS.pieces[current.id]
              );
            }
          }
        }
      }

      ctx.fillStyle = COLORS.panel;
      ctx.beginPath();
      ctx.roundRect(320, 55, 170, 60, 10);
      ctx.roundRect(320, 215, 170, 180, 10);
      ctx.fill();

      ctx.fillStyle = COLORS.text;
      ctx.font = "bold 24px system-ui, sans-serif";
      ctx.textAlign = "center";
      ctx.fillText("Score", 405, 42);
      ctx.fillText("Next", 405, 202);
      ctx.fillText(String(score), 405, 94);

      const previewSize = 28;
      const pw = nextPiece.shape[0].length * previewSize;
      const ph = nextPiece.shape.length * previewSize;
      const px0 = 405 - pw / 2;
      const py0 = 305 - ph / 2;
      for (let r = 0; r < nextPiece.shape.length; r++) {
        for (let c = 0; c < nextPiece.shape[r].length; c++) {
          if (nextPiece.shape[r][c]) {
            drawCell(px0 + c * previewSize, py0 + r * previewSize, previewSize, COLORS.pieces[nextPiece.id]);
          }
        }
      }

      if (gameOver) {
        ctx.fillStyle = "rgba(0, 0, 0, 0.65)";
        ctx.fillRect(BOARD_X, BOARD_Y, COLS * CELL, ROWS * CELL);
        ctx.fillStyle = "#ffffff";
        ctx.font = "bold 32px system-ui, sans-serif";
        ctx.fillText("GAME OVER", 405, 470);
        ctx.font = "16px system-ui, sans-serif";
        ctx.fillText("Press any key / tap", 405, 505);
        ctx.fillText("to restart", 405, 528);
      }
    }

    function unlockAudio() {
      if (audio.muted) {
        audio.muted = false;
        audio.play().catch(() => {});
        audioUnlocked = true;
        syncAudioButton();
        return;
      }
      if (audio.paused) {
        attemptPlay({ allowMutedFallback: false });
      }
    }

    window.addEventListener("pointerdown", unlockAudio, { passive: true });
    window.addEventListener("keydown", unlockAudio);

    document.getElementById("toggleAudio").addEventListener("click", () => {
      if (audio.paused) {
        attemptPlay({ allowMutedFallback: false });
      } else if (audio.muted) {
        audio.muted = false;
        audioUnlocked = true;
        syncAudioButton();
      } else {
        audio.pause();
        syncAudioButton();
      }
    });

    window.addEventListener("keydown", e => {
      if (gameOver) {
        resetGame();
        return;
      }
      if (e.key === "ArrowLeft") moveHorizontal(-1);
      else if (e.key === "ArrowRight") moveHorizontal(1);
      else if (e.key === "ArrowDown") {
        e.preventDefault();
        stepDown(true);
      } else if (e.key === "ArrowUp") {
        e.preventDefault();
        rotateCurrent();
      }
    });

    let touchStart = null;
    canvas.addEventListener("pointerdown", e => {
      if (gameOver) {
        resetGame();
        return;
      }
      touchStart = { x: e.clientX, y: e.clientY };
    });
    canvas.addEventListener("pointerup", e => {
      if (!touchStart || gameOver) return;
      const dx = e.clientX - touchStart.x;
      const dy = e.clientY - touchStart.y;
      const rect = canvas.getBoundingClientRect();
      const relX = (e.clientX - rect.left) / rect.width;
      const relY = (e.clientY - rect.top) / rect.height;

      if (Math.max(Math.abs(dx), Math.abs(dy)) > 28) {
        if (Math.abs(dx) > Math.abs(dy)) moveHorizontal(dx > 0 ? 1 : -1);
        else if (dy > 0) stepDown(true);
        else rotateCurrent();
      } else if (relY < 0.25) {
        rotateCurrent();
      } else if (relX < 0.35) {
        moveHorizontal(-1);
      } else if (relX > 0.65) {
        moveHorizontal(1);
      } else {
        stepDown(true);
      }
      touchStart = null;
    });

    songSelect.addEventListener("change", () => {
      songInfo = packedConfig.songs.find(s => s.file === songSelect.value) || songInfo;
      savePrefs();
      syncTitle();
      applyMusic(true);
    });

    document.getElementById("restart").addEventListener("click", resetGame);

    if (isFirstOpen) savePrefs();
    syncTitle();
    applyMusic(true);
    window.addEventListener("load", () => {
      if (audio.paused) attemptPlay({ allowMutedFallback: true });
    }, { once: true });
    resetGame();

    let last = performance.now();
    function loop(now) {
      const dt = now - last;
      last = now;
      if (!gameOver) {
        dropTimer += dt;
        if (dropTimer >= 200) {
          dropTimer = 0;
          stepDown(false);
        }
      }
      draw();
      requestAnimationFrame(loop);
    }
    requestAnimationFrame(loop);
  </script>
</body>
</html>
"""


def output_dir() -> Path:
    if "__file__" in globals():
        return Path(__file__).resolve().parent
    return Path(os.getcwd()).resolve()


def film(facts: dict):
    payload = {
        "songs": [
            {"name": name, "artist": artist, "file": fname}
            for name, artist, fname in SONG_MAP.values()
        ]
    }
    return facts, json.dumps(payload).encode("utf-8")


def browser(facts: dict, open_tab: bool = True) -> Path:
    facts_out, packed = film(facts)
    page = output_dir() / "index.html"

    safe_facts = json.dumps(facts_out).replace("</", "<\\/")
    safe_title = facts_out["title"].replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    packed_b64 = base64.b64encode(packed).decode("ascii")

    html = (
        PAGE.replace("__TITLE__", safe_title)
        .replace("__FACTS__", safe_facts)
        .replace("__PACKED__", packed_b64)
    )
    page.parent.mkdir(parents=True, exist_ok=True)
    page.write_bytes(html.encode("utf-8"))
    print(f"wrote {page}")
    if open_tab:
        try:
            webbrowser.open(page.as_uri())
        except Exception as exc:
            print(f"browser open skipped: {exc}")
    return page


def main():
    song_name, song_artist, music_file = SONG_MAP["1"]
    browser(
        {
            "title": f"Tetris: Classic Mode | OST: {song_name} by {song_artist}",
            "song": song_name,
            "artist": song_artist,
            "music_file": music_file,
        },
        open_tab=True,
    )


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"ERROR: {type(exc).__name__}: {exc}", file=sys.stderr)
        raise
