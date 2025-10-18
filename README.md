# Frontend statico (frontend_static)

Questa cartella contiene file HTML/CSS/JS standalone per la grafica del sito.

File principali:
- index.html: struttura HTML. Modifica header, placeholder e markup come preferisci.
- styles.css: stili principali e variabili per il tema. Modifica le variabili in cima per cambiare colori, radius, larghezza.
- app.js: logica JavaScript che chiama le API (/api/brands e /api/listings) e rende le card. I commenti nel file spiegano dove modificare il comportamento.

Come usare:
- Copia i file in una cartella servita dal tuo server (es. /static) o apri index.html in ambiente di sviluppo con un server locale.
- Assicurati che le chiamate a /api puntino al backend (puoi modificare la variabile apiBase in app.js se necessario).
