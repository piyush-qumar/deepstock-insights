# Running DeepStock Insights in Docker (lightweight, Colima)

The API image trains the model at build time from the scraped CSVs, then ships only the
code and the trained artifacts. It needs no database and idles at about 150–250 MB of RAM.

## One-time setup (Colima instead of Docker Desktop)

```bash
brew install colima docker docker-compose
colima start --cpu 2 --memory 2 --disk 20 --vm-type vz --vz-rosetta
```

`--vm-type vz` uses Apple's Virtualization framework, which is lighter than QEMU on Apple Silicon.
Stop the VM when you are done to give the memory back: `colima stop`.

## Run

```bash
docker compose up --build          # API on http://localhost:8000/docs
```

With MongoDB and the raw `/raw/*` endpoints:

```bash
docker compose --profile mongo up -d --build
docker compose --profile mongo run --rm loader     # load the CSVs into MongoDB once
```

The React Native app runs natively (`cd frontend && npm run ios`) and calls `localhost:8000`.

## Memory budget

| Container | Limit |
|---|---|
| api | 512 MB |
| mongo (opt-in) | 512 MB, WiredTiger cache capped at 256 MB |
