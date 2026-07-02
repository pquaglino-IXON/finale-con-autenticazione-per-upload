# Video Server (Flask + Docker)

Server web che mostra un video in loop diverso in base alla URL, es:

- `http://<host>/vid01/`
- `http://<host>/vid02/`
- `http://<host>/vid03/`

Il numero di video non è definito a priori: la route `/<nome>/` cerca
automaticamente un file `<nome>.mp4` (o `.webm` / `.ogg`) nella cartella
video montata come volume.


## Struttura

```
videoserver/
├── app.py
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── .env.example
├── .gitignore
└── templates/
    ├── player.html   # pagina con il video in loop
    ├── index.html    # elenco video + upload + elimina
    └── 404.html
```

## Come usarlo

1. Crea una cartella `videos/` accanto al `docker-compose.yml` (può anche
   restare vuota: i video si possono caricare direttamente dall'interfaccia
   web), ad esempio:

   ```
   videos/
   ├── vid01.mp4
   ├── vid02.mp4
   └── vid03.mp4
   ```

2. Copia `.env.example` in `.env`, genera una `SECRET_KEY` tua e imposta
   utente/password per l'accesso alla pagina di gestione:

   ```bash
   cp .env.example .env
   python3 -c "import secrets; print(secrets.token_hex(32))"
   # incolla il risultato come valore di SECRET_KEY dentro .env
   ```

   Poi modifica `AUTH_USERNAME` e `AUTH_PASSWORD` in `.env` con le
   credenziali che vuoi usare per accedere a `/`.

3. Avvia il servizio:

   ```bash
   docker compose up -d --build
   ```

4. Apri nel browser:

   - `http://<ip-server>/vid01/`
   - `http://<ip-server>/vid02/`
   - `http://<ip-server>/vid03/`
   - `http://<ip-server>/` mostra l'elenco dei video, con form per
     caricarne di nuovi e pulsante per eliminare quelli esistenti

Per aggiungere un nuovo video basta caricarlo dalla pagina `/`, oppure
copiare il file (es. `vid04.mp4`) direttamente nella cartella `videos/`
sull'host: non serve toccare il codice né riavviare il container, la
route `/vid04/` funzionerà subito.

## Note tecniche

- Il volume `./videos:/videos` è montato in lettura/scrittura, perché
  upload ed eliminazione richiedono di poter modificare la cartella.
  I video restano comunque fisicamente separati dall'immagine Docker.
- `SECRET_KEY` firma i cookie di sessione usati dai messaggi flash
  (conferme di upload/eliminazione). Va sempre impostata a un valore
  casuale tuo tramite `.env` — non lasciare mai il default nel codice
  in un deployment esposto in rete.
- Lo streaming usa `send_file(..., conditional=True)`, che supporta le
  richieste HTTP Range: questo permette al tag `<video>` di bufferizzare
  e fare seek correttamente anche su file di grandi dimensioni.
- In produzione l'app gira con `gunicorn` invece del server di sviluppo
  Flask (già configurato nel Dockerfile).
- Se metti il servizio dietro un reverse proxy (nginx/Traefik) per servire
  su porta 80/443 con più host, ricordati di abilitare il supporto alle
  richieste Range anche lì.
- I nomi dei video accettati nella route sono filtrati per evitare path
  traversal (niente `/` o `..` nel nome), e i file caricati passano da
  `secure_filename` per lo stesso motivo.
- Il limite dimensione upload di default è 2 GB, configurabile con la
  variabile d'ambiente `MAX_UPLOAD_MB`.
- La pagina di gestione (`/`), l'upload (`/upload`) e l'eliminazione
  (`/delete/<nome>`) sono protette da autenticazione HTTP Basic, con
  credenziali impostate tramite `AUTH_USERNAME` e `AUTH_PASSWORD` in
  `.env`. Le pagine di riproduzione (`/<nome>/` e `/<nome>/stream`)
  restano pubbliche, così le webcam sono visibili a chiunque ma solo
  chi conosce le credenziali può caricare o cancellare video.
  ⚠️ HTTP Basic Auth invia le credenziali codificate (non cifrate) ad
  ogni richiesta: se esponi il servizio oltre alla rete locale, mettilo
  dietro HTTPS (es. reverse proxy con certificato TLS), altrimenti le
  credenziali viaggiano in chiaro sulla rete.

# Configurazione per IXON SecureEdge Pro
![IXON](ixon_config.png)