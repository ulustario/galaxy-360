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
- CG_cpu_cores/CG_quota_cores, CG_RAM e limite: cgroup v2 quando visibile, comprensivo di altri processi e cache nella stessa cgroup. CG_lifetime_peak è memory.peak della cgroup dall'inizio della sua vita (non resettato dal wrapper, non il picco di una singola fase); CG_anon e CG_file separano memoria anonima e dati file/page-cache da memory.stat. `memory.current` è corrente al campione ma include cache accumulata dalle fasi precedenti, non RSS del compilatore. NA non significa zero o illimitato. CPU_cores 2.0 significa due core occupati mediamente nell'intervallo. Se manca memoria limite, non inventarlo.
- RAM_total/avail: /proc/meminfo; build_tree_RSS: somma RSS dell'albero ricostruito da PPID, ricorsivamente, più sessione/PGID dedicata e discendenti già osservati anche se orfani o in nuova sessione (identità PID+starttime, deduplicati). Non misura PSS: pagine condivise possono contare più volte. PGID_RSS e PGID_procs conservano la metrica precedente come confronto. Il nuovo TSV contiene `tree_rss_mib`/`tree_processes` e conserva `group_rss_mib`/`group_processes`. Un figlio che cambia sessione e diventa orfano interamente tra due campioni può sfuggire; un picco tra campioni non è misurato.
- Disk_R/W: delta dei settori di dischi interi riconosciuti (sd/vd/xvd/nvme/mmcblk), non partizioni/loop/device-mapper; cache e writeback possono spostare l'I/O nel tempo; non è il traffico esclusivo del build. CG_R/W: somma byte per dispositivo visibile in io.stat; stratificazione può duplicare il conteggio. NA se indisponibile.
- work_free e shm_free: statvfs per workspace e /dev/shm, in MiB. La capienza tmpfs non equivale a RAM libera. Tutti i campi usano MiB (2^20 byte).
- sample_ms misura tempo del solo campionamento contatori (/proc e statvfs), non tutta la CPU del wrapper, né il costo di upload. Nessuna cmdline, username, ambiente, token, file sorgente, payload o nome di processo viene riportato. Non stampa nemmeno il comando avvolto; il build può naturalmente produrre i propri log. Il wrapper non fa richieste di rete.
- Il wrapper conserva un normale codice di uscita del comando. SIGINT/SIGTERM sono inoltrati al gruppo dedicato e ai discendenti identificati anche fuori PGID; dopo 5 s stop forzato dei soli processi di build identificati se ignorano la richiesta. Ricontrollo PID+starttime prima di segnalare un discendente; non si inviano segnali a gruppi arbitrari.  uscita convenzionale 128+segnale. Se il TSV non è disponibile il build continua con log live.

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

Regressione v2 (albero processo): figlio sintetico in sessione propria (`start_new_session=True`) con 48 MiB allocati, 2.72 s, 4 campioni. Tree_RSS campionato 61.38 MiB / 2 processi, PGID_RSS 7.75 MiB / 1 processo: prima la misura saltava il figlio. 4.36 ms di campionamento totali (0.160%), exit 0. Test orfano osservato e PID riusato nel self-test. Cancel reale con padre e figlio detached che ignorano SIGTERM: dopo circa 5 s dalla richiesta entrambi non più presenti nell'albero, RSS 0, child_exit=-9, exit143. Nessuna cmdline letta o pubblicata.

## A/B RAM disk: prima misurare, poi decidere

Non montare tmpfs, non usare sudo, non spostare cache toolchain o tutto il repository. Solo se la telemetria indica autentico collo I/O (iowait/disk e non CPU o RAM già sotto pressione), valutare in una fase breve e opt-in **sullo stesso runner**:

1. Bloccare commit, toolchain, CMake flags, target e -j; scegliere un target limitato già noto che compila senza asset. Misurare baseline workspace normale: wall, picco RSS campionato, iowait, output e verifiche.
2. Misurare dimensione della directory di build baseline; cap disponibile per B = min(512 MiB nella prima prova, metà dello spazio libero /dev/shm, un quarto di MemAvailable, un quarto del margine cgroup se esposto). Se manca spazio, il margine è dubbio o il build previsto supera cap, saltare B. Il cap è una soglia di ammissione/stima, non una quota imposta a tmpfs: monitorare durante B; interrompere se la directory oltrepassa cap o si erode il margine. Non usare dati commerciali, file di terzi o build interi.
3. B: directory privata temporanea con `mktemp -d /dev/shm/jet2-ab.XXXXXX` (o galaxy-ab), soltanto output intermedi, sorgenti e toolchain sul disco normale. `trap` per cancellare esattamente quella directory al termine, mai /dev/shm intero. I risultati che servono sono copiati sul disco solo dopo verifica, entro il budget. Nessuna modifica persistente ai mount/cache.
4. Confronto sequenziale A/B e, se sostenibile, B/A per limitare il vantaggio della cache OS; stessa configurazione e parallelismo. Entrambi con ccache disattivata oppure cache identica, mai cancellare quella condivisa. Non ripetere una build completa della toolchain per questo esperimento; non lanciare nuovi job GitHub senza coordinamento.
5. Confrontare wall di compilazione/link, tempo I/O e memoria minima; controllare codice di uscita e output equivalenti (hash se build riproducibile, formato/simboli/test negli altri casi). Adottare RAM disk solo con miglioramento replicabile e margine RAM adeguato. Se il runner è CPU-bound o il vantaggio marginale, mantenere il disco normale.

Nessun benchmark RAM disk è stato avviato qui; il wrapper serve proprio a decidere da dati reali.


## Primo esempio reale Jet2 (Batch26, artifact 18261202274)

| Fase | Durata s | CPU picco / media ponderata | iowait picco / media ponderata | Scrittura fisica totale stima MiB | Cgroup RAM max MiB | RAM disponibile min MiB |
|---|---:|---:|---:|---:|---:|---:|
| core | 194.13 | 100 / 98.87% | 10.31 / 0.107% | 1820.9 | 3343.19 | 14373.67 |
| native-data | 15.23 | 99.85 / 85.06% | 0 / 0% | 85.8 | 3869.07 | 14393.63 |
| renderer-group | 4.37 | 68.56 / 68.56% | 0.06 / 0.06% | 6.29 | 3396.49 | 14749.84 |
| gameaudio | 6.83 | 97.36 / 97.36% | 0.04 / 0.04% | 4.24 | 3428.12 | 14654.40 |
| main | 14.57 | 75.63 / 68.17% | 0.02 / 0.016% | 39.44 | 3799.86 | 14355.46 |

4 CPU VM totali/affinity, RAM totale 15983.88 MiB (15.61 GiB), massimo load1 8.53, minimo MemAvailable 14355.46 MiB (14.02 GiB), massimo memory.current campionato 3869.07 MiB (3.78 GiB: cgroup intera, include cache; non misura RSS del compilatore). La versione v1 non legava i figli Ninja con PGID diverso: RSS 17.27 MiB max era sottostimato, non usarlo come picco RAM di compilazione. memory.peak non era raccolto in quell'artifact. /dev/shm libero 7991.86 MiB (7.80 GiB), disco workspace min 84490.05 MiB. Le letture fisiche sono praticamente nulle (solo renderer 0.044 MiB stimati), core scrive al massimo 96.89 MiB/s nell'ultimo intervallo, iowait breve 10.31%. Il costo di campionamento core è 212.37 ms (~0.109% wall). Tutte le cinque fasi builder concluse correttamente.

**Conclusione:** il core è in larga parte CPU-bound (media 98.87%); RAM ampiamente libera, I/O wait medio soltanto 0.107%. Il singolo picco di scrittura finale non dimostra un collo permanente. Non spostare l'intera build su tmpfs in base a questi dati. Semmai, su esplicita decisione e stesso runner, esperimento A/B controbilanciato su un target core selezionato, dimensione output baseline <=512 MiB, tempi comparati a parità di flags/parallelismo/cache. La grossa scrittura del core (1.8 GiB stimati) non equivale alla dimensione della directory e non autorizza da sola il trasferimento. Prima acquisire il nuovo picco tree_RSS reale.
