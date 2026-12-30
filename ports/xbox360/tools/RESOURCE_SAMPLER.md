# Telemetria live del runner Linux, opt-in

Non cambia compilatore, cache, job parallelism o workflow. Nessuna dipendenza oltre Python 3 e Linux /proc. Avvolgere **solo la fase da misurare**, non il job intero:

```bash
python3 -B ports/xbox360/tools/resource_sampler.py \
  --interval 12 --workspace "$PWD" --tsv "$RUNNER_TEMP/build-resources.tsv" \
  -- cmake --build out -j4
```

Sostituire il comando con quello reale (stesso numero di job e opzioni). Il compilatore continua a scrivere su stdout/stderr. Ogni 12 s e all'uscita il wrapper stampa una riga `RESOURCE` nei log live; `RESOURCE_SUMMARY` riassume durata, campioni, picco RSS campionato, costo di campionamento e codice di uscita. Il TSV è compatto e può essere caricato come artifact separato.

## Interpretazione

- CPU%, iowait%, numero CPU e load: contatori di tutta la VM, non esclusivamente del compilatore; primo campione senza delta = NA.
- CG_cpu_cores/CG_quota_cores, CG_RAM e limite: cgroup v2 quando visibile, comprensivo di altri processi nella stessa cgroup. NA non significa zero o illimitato. CPU_cores 2.0 significa due core occupati mediamente nell'intervallo. Se manca memoria limite, non inventarlo.
- RAM_total/avail: /proc/meminfo; build_RSS: somma RSS dei processi nel solo process group creato per il build (non misura PSS; pagine condivise possono contare più volte). Processi che creano sessioni proprie possono sfuggire al conteggio. Picco campionato, non picco esatto istantaneo.
- Disk_R/W: delta dei settori di dischi interi riconosciuti (sd/vd/xvd/nvme/mmcblk), non partizioni/loop/device-mapper; cache e writeback possono spostare l'I/O nel tempo; non è il traffico esclusivo del build. CG_R/W: somma byte per dispositivo visibile in io.stat; stratificazione può duplicare il conteggio. NA se indisponibile.
- work_free e shm_free: statvfs per workspace e /dev/shm, in MiB. La capienza tmpfs non equivale a RAM libera. Tutti i campi usano MiB (2^20 byte).
- sample_ms misura tempo del solo campionamento contatori (/proc e statvfs), non tutta la CPU del wrapper, né il costo di upload. Nessuna cmdline, username, ambiente, token, file sorgente, payload o nome di processo viene riportato. Non stampa nemmeno il comando avvolto; il build può naturalmente produrre i propri log. Il wrapper non fa richieste di rete.
- Il wrapper conserva un normale codice di uscita del comando. SIGINT/SIGTERM sono inoltrati al gruppo dedicato, con stop forzato del solo gruppo dopo 5 s se ignora la richiesta; uscita convenzionale 128+segnale. Se il TSV non è disponibile il build continua con log live.

## Integrazione Actions proposta, non attiva

Usare uno step condizionale o un input manuale `telemetry`; quando attivo avvolgere gli step di compilazione esistenti e usare un nome TSV diverso per ogni target. Non lanciare un workflow extra solo per la telemetria. Come step successivo nel workflow già coordinato:

```yaml
- name: Conserva telemetria compilazione
  if: always()
  uses: actions/upload-artifact@v4
  with:
    name: build-resource-telemetry
    path: ${{ runner.temp }}/build-resources*.tsv
    if-no-files-found: ignore
    retention-days: 7
```

Verificare il nome artifact/step rispetto al workflow corrente; durante la cancellazione l'upload potrebbe non avvenire, ma le righe RESOURCE già stampate restano nei log. Non inviare metriche a servizi esterni.

## Test host (non runner GitHub)

`python3 -B ports/xbox360/tools/resource_sampler.py --self-test`: PASS.
Smoke reale su computer cloud Linux: comando sintetico CPU + 8 MiB allocati, 2.17 s, 4 campioni, RSS campionato 13.62 MiB, total_sample_ms=2.77 (0.127% del wall time; un campione 0.56–0.82 ms). CPU/VM RAM e disco leggibili, cgroup non esposta in quella sessione (NA). Exit 0. Ulteriore comando exit 7 conservato. SIGTERM al wrapper durante un figlio che ignorava SIGTERM: gruppo terminato entro ~5.5 s, child_exit=-9, exit=143. TSV validato via stdout (nessun file di test persistente). Questi sono numeri della prova cloud locale, non una misura del runner GitHub.

## A/B RAM disk: prima misurare, poi decidere

Non montare tmpfs, non usare sudo, non spostare cache toolchain o tutto il repository. Solo se la telemetria indica autentico collo I/O (iowait/disk e non CPU o RAM già sotto pressione), valutare in una fase breve e opt-in **sullo stesso runner**:

1. Bloccare commit, toolchain, CMake flags, target e -j; scegliere un target limitato già noto che compila senza asset. Misurare baseline workspace normale: wall, picco RSS campionato, iowait, output e verifiche.
2. Misurare dimensione della directory di build baseline; cap disponibile per B = min(512 MiB nella prima prova, metà dello spazio libero /dev/shm, un quarto di MemAvailable, un quarto del margine cgroup se esposto). Se manca spazio, il margine è dubbio o il build previsto supera cap, saltare B. Il cap è una soglia di ammissione/stima, non una quota imposta a tmpfs: monitorare durante B; interrompere se la directory oltrepassa cap o si erode il margine. Non usare dati commerciali, file di terzi o build interi.
3. B: directory privata temporanea con `mktemp -d /dev/shm/jet2-ab.XXXXXX` (o galaxy-ab), soltanto output intermedi, sorgenti e toolchain sul disco normale. `trap` per cancellare esattamente quella directory al termine, mai /dev/shm intero. I risultati che servono sono copiati sul disco solo dopo verifica, entro il budget. Nessuna modifica persistente ai mount/cache.
4. Confronto sequenziale A/B e, se sostenibile, B/A per limitare il vantaggio della cache OS; stessa configurazione e parallelismo. Entrambi con ccache disattivata oppure cache identica, mai cancellare quella condivisa. Non ripetere una build completa della toolchain per questo esperimento; non lanciare nuovi job GitHub senza coordinamento.
5. Confrontare wall di compilazione/link, tempo I/O e memoria minima; controllare codice di uscita e output equivalenti (hash se build riproducibile, formato/simboli/test negli altri casi). Adottare RAM disk solo con miglioramento replicabile e margine RAM adeguato. Se il runner è CPU-bound o il vantaggio marginale, mantenere il disco normale.

Nessun benchmark RAM disk è stato avviato qui; il wrapper serve proprio a decidere da dati reali.
