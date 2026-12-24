# Reader

A private EPUB reader. It runs fully in the browser: no server, account or API cost.
Books are stored only on the device you add them on. Do not commit books to this repo.

## Publish on GitHub Pages
1. Create a repository and upload index.html, sw.js, manifest.webmanifest and icon.png to its root.
2. In Settings > Pages, choose "Deploy from a branch", branch main, folder / (root).
3. Open the Pages address in Safari, tap Share, then Add to Home Screen.
4. Open it from the home screen and add your books there.

The site is public on a free GitHub account, but your books are not on it.
## Better voices
Aa > Better voices makes Heart or Michael audio for a book on the device itself. Text is never uploaded;
the voice model (about 90 MB) is downloaded once from Hugging Face. A laptop is best for a whole book:
make the audio, tap Save audio file, copy the file to the phone, and add it to the same book there.

Includes JSZip (MIT), ONNX Runtime Web (MIT), Kokoro voices and text rules from kokoro-js (Apache 2.0),
lamejs (LGPL 3.0) and phonemizer.js (Apache 2.0), which contains eSpeak NG (GPL 3.0).
