# Skorstensskytten
Detaljer: [`docs/anteckningar.md`](docs/anteckningar.md) (grep på rubriken, läs inte hela).

Julspel i en enda fil, `index.html` (canvas + WebAudio, inget bygge, inga beroenden). Ligger på GitHub Pages från `main`: en push publicerar.

- Känslosiffrorna (tyngdkraft, kraft, dragsträcka) står överst i skriptet, bybornas texter i `FOLK`.
- Spelet och provet använder samma `steg()` för pilens flykt. Ändra banan bara där.
- Före commit, gärna samtidigt: `tools/prova.py banor`, `tools/prova.py barnbanor`, `tools/prova.py spel <mapp för bilder>`. Titta på bilderna.
