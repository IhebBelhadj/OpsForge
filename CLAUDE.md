# OpsForge

Lab that provisions a **distributed environment spread over simulated distant sites** (multi-cloud /
multi-region) on one Linux host, with realistic WAN conditions and minimal RAM. Read `docs/PLAN.md` before
structural changes; it has the phases, acceptance criteria and design decisions.

**Now: Phase 11's split** (docs/PLAN.md Phase 11, "Split into two repositories"): steps 1-6 done (2026-10-26:
OpsForge Academy moved to its own repository, `opsforge-academy`). OpsForge owns everything lab-side (topology,
scenarios, the step language, `.opsforge/`) and serves the API; Academy is a standalone learning platform that reaches
OpsForge only through it (a URL and a token), possibly from another machine; nothing here may read or assume an
Academy checkout. **Step 7, sandboxes: done** (2026-10-26: an API resource per lab/challenge attempt, sized by the
course's requirements, always cleaned up by OpsForge; `lab/sandboxes.py`; Academy runs every attempt in one and the
six core labs passed live through them). **Released `v1.0.0`** (2026-10-26, `VERSION`): contract 1.0 is frozen;
changes to it are minors (additions: `CONTRACT_MINOR` + a row in contract/README.md) or a major. **Released
`v1.2.0`** (2026-12-12): contract 1.2 (environments, programs). Contract minor 3 (1.3.0, named `run` steps' output) on
branch `feat/manifest-grading`.
Current status: **Phase 10 done** (2026-10-24): teaching labs. Packs of YAML (now Academy's `labs/`: curricula → levels →
labs with probe/quiz/confirm checks, badges); all 6 core labs pass on the live stretched lab and leave `verify` green.
Its Python server and UI were removed in Phase 11's split step 3 (2026-10-25) and the packs moved to Academy; the
learner's Phase 10 history stays in `.opsforge/labs.db` for Academy's `migrate-legacy`.
**Phase 9 done** (2026-10-23): geo-aware DNS: every gateway's dnsmasq answers `www.global.lab`
(`render.GEO_NAME`) with the nearest site whose ingress passes `opsforge-geo`'s health check (own site first, then
by link RTT); scenario `geo-dns-failover` (c's ingress dark → b in ~5 s, back in ~1 s).
**Phase 8 done** (2026-10-23): per-node `cluster:` (default `lab` = Phase 4's stretched cluster);
`topologies/multi-cluster.yml` (one cluster per site, via `OPSFORGE_TOPOLOGY`) linked by Skupper 2.2.3 (site per
cluster in namespace `mesh`, nodeport link access over the VPN, link cost = RTT); scenario `cluster-failover` (2 failed
requests when the serving cluster is lost); multi-cluster idles at 4450 MiB anon+kernel, pool 12 GiB.
**Phase 7 done** (2026-10-23): optional `ci` node (role `ci`, site a): Gitea 28 + Actions, one
`gitea-runner` in host mode building with buildah, `docker-registry` over TLS with the node's lab certificate; Flux
(source + kustomize controllers) applies Gitea's `opsforge/deploy` repo; the pipeline commits each image tag there.
Reference workload `webapp` (Go + PostgreSQL in region a) at `/app` on every site's ingress; scenario `ci-rollout`
(push → all sites in ~1 min); 2217 MiB anon+kernel idle with CI, pool 8.95 GiB.
**Phases 5 and 6 done** (2026-10-23): monitoring node `mon` (VictoriaMetrics + Grafana, exporters everywhere,
blackbox probes per site pair from each gateway, three dashboards); fault commands `degrade`/`mtu`/`flap`
and the scenario runner (`scenarios/*.yml`, 5 scenarios passing); 1635 MiB anon+kernel idle, pool 6.47 GiB.
Phase 4 done: stretched K3s v1.37.1 in **unprivileged** containers (profile `k3s-node`), flannel vxlan inside the
VPN, per-site Traefik ingress, zot cache `opsforge-cache`, `opsforge kubectl`. Phase 2.5 done except **reboot
survival** (needs a host reboot by the user). **Next:** not planned yet (open: Windows nodes, the
reboot-survival check).

## Layout / index

| Path | What it is |
|---|---|
| `docs/PLAN.md` | Roadmap: Incus system containers + per-site gateways + WAN core router (netem) + K3s. |
| `topology.yml` | Single source of truth: transit net, sites (VPC + public IP), links (rtt/jitter/loss/rate), nodes. The stretched layout (one K3s cluster). |
| `topologies/` | Other layouts and environment documents, used with `./opsforge env apply <path>` or `OPSFORGE_TOPOLOGY=<path>` (every command, inherited by nested `./opsforge`): `multi-cluster.yml`, `one-site.yml` (Phase 12: one K3s server, no VPN). |
| `contract/environment.schema.json` | JSON Schema for `topology.yml` and every environment document (Phase 12: part of the contract); cross-reference/address checks live in `opsforge` (`topology_errors`). |
| `opsforge` | Python 3 CLI (stdlib + PyYAML + jsonschema): validation, Incus orchestration, `verify` checks. Implemented: `validate`, `preflight`, `smoke`, `up`, `down`, `status`, `link`, `verify`, `render`, `provision`, `ssh`, `forward`, `capture`, `gc`, `snapshot`, `restore`, `kubectl`, `partition`, `degrade`, `mtu`, `flap`, `heal`, `scenario`, `api` (incl. `api serve`), `env`. |
| `lab/render.py` | Pure topology → plan: images (`IMAGES`), Incus networks, `Instance`s with limits/NICs/files/profiles, the `k3s-node` profile, the image cache (`render_cache`, zot config), generated nft rulesets, boot scripts, the wan-core tc script, the SSH client config and the Ansible inventory. No Incus calls. |
| `ansible/` | `site.yml` (base on all; dns on gateways then nodes; pki on nodes; ci on the ci node; k3s on the server, then agents, then the demo + monitoring (+ Flux with a ci node) manifests once every node is Ready; exporters on all; monitoring on `mon`), `roles/{base,dns,pki,ci,k3s,exporters,monitoring}`, `ansible.cfg`. `inventory/hosts.yml` is generated by `up`/`provision` (gitignored). |
| `lab/scenario.py` | Pure scenario-file logic (incl. the `program` step's checks): validation (`errors`), `${ip:host}`/`${public:site}` placeholders, ping/http/transfer output parsing, `expect` conditions (safe arithmetic on metrics), run comparison. |
| `contract/` | The API contract (owner): `toolchain.schema.json`, `openapi.yaml`, `golden/`, `README.md` (versioning rules, table of minors). |
| `lab/apiserver.py` | `opsforge api serve`: the contract over HTTP (`contract/openapi.yaml`, port 8091): token, jobs, workspaces, WebSocket terminal. Stdlib only. |
| `lab/contract.py` | `opsforge api` helpers: contract version (`CONTRACT`, `CONTRACT_MINOR`), input checks, `${ns}`, `step_errors` (validate-steps). |
| `scenarios/` | `<name>.yml` experiments run by `opsforge scenario <name>`; `manifests/` holds what they apply to the cluster. Results: `.opsforge/results/`. |
| `.opsforge/` | Generated controller state (gitignored, survives `down`): `ssh/` client key, per-instance host keys, config, known_hosts; `pki/` lab CA; `wg/` gateways' WireGuard keys; `forwards/` one control socket + JSON per `opsforge forward` tunnel; `captures/` pcaps from `opsforge capture`; `k3s/` K3s binary, join tokens, Flux/Skupper CLIs and manifests; `kubeconfig-<cluster>` (from `provision`); `cache/` big downloads (Grafana's .deb); `grafana-admin` password; `gitea-admin` password and `ci/` (Gitea secrets, bot and database passwords); `results/` scenario runs; `environment.yml` the active environment (`env apply`). |
| `scripts/host-setup.sh` | One-time, idempotent **root** setup for Arch: packages, subuid/subgid, kernel modules, sysctls, Docker coexistence, Incus preseed, `incus-admin` group. |
| `lab/host/` | Files installed by host-setup: `modules-load.conf`, `sysctl.conf`, `incus-preseed.yaml`, Docker `DOCKER-USER` rules script + systemd unit. |
| `tests/` | pytest unit tests for `render.py`, `topology_errors`, CLI helpers, scenarios and `opsforge api` (`test_api.py`: contract, golden fixtures, validate-steps; `test_apiserver.py`: the HTTP API; no Incus needed); CI in `.github/workflows/check.yml`. |
| `scripts/k3s-spike.sh` | Phase 2.5 throwaway unprivileged-K3s check (creates and removes `opsforge-k3s-spike` + a profile of the same name). |
| `Makefile` | `make check` (shellcheck, yamllint, py_compile, ansible-lint, topology validation, pytest: Python only), `make preflight`, `make smoke`, `up`/`provision`/`verify`. |
| `CHANGELOG.md` | Releases (semver from `v1.0.0`); phase history stays in `docs/PLAN.md`. |

## Host facts that drive the design

- Arch Linux, 12 threads, 14 GB RAM, ext4 root (~59 GB free): RAM is the tight resource. Prefer the lightest
  option and measure (`./opsforge smoke` prints idle container memory). Measured: Debian 13 container idles at
  113 MiB. Incus storage pool `default` is btrfs on a sparse loop file capped at 25 GiB.
- **Partial-upgrade state**: the pacman DB is synced but ~729 updates are not installed. Don't `pacman -S` new
  packages until the user has run `pacman -Syu` (+ reboot); the local `shellcheck` is broken because of this, so
  the Makefile falls back to the `koalaman/shellcheck` Docker image.
- **incus-admin group and tmux**: the user's tmux server predates their `incus-admin` membership, so new panes
  lack it. If `incus` reports permission denied, the user must run `newgrp incus-admin` then `claude --continue`
  (or restart tmux). `sg` is not installed.
- `sudo` needs a password: never run privileged commands yourself. Put them in `scripts/host-setup.sh` (or a new
  root script) and ask the user to run it with `! sudo ...`.
- Docker is installed and running. Its iptables `FORWARD` DROP policy drops Incus bridge traffic unless
  `opsforge-docker-user.service` adds `DOCKER-USER` accepts for `incusbr+` and `of-+`.

## Conventions

- **Network naming/addressing**: lab Incus networks are prefixed `of-` (interface names ≤ 15 chars, so site ids
  ≤ 6 chars). Never reuse reserved ranges: `10.99.0.0/24` (incusbr0), `172.17.0.0/16` (docker0),
  `10.42.0.0/16`/`10.43.0.0/16` (K3s). These are enforced in `RESERVED_NETS` in `opsforge`; keep it in sync
  with `lab/host/incus-preseed.yaml`.
- Link semantics: `rtt` is round-trip (applied rtt/2 per direction); `jitter` is RTT stddev (jitter/√2 per
  direction); `loss`/`rate` are per direction. netem always gets a `rate` so jitter cannot reorder packets.
- Lab wiring (docs/PLAN.md §3 "Wiring"): bridges `of-<site>` (VPC) and `of-<site>-wan` (gateway↔wan-core),
  no host addresses on either. Routers are `wan-core` and `<site>-gw`; gateway is VPC `.1`, nodes `.11`+.
  Lab instances are tagged `user.opsforge.role` (and `.site`); `down` deletes those plus managed `of-*` networks.
- `up` is incremental: it compares each instance's `user.opsforge.spec` with `render.fingerprint()` and
  rewires + re-pushes + restarts only what changed (see `docs/PLAN.md` Phase 2.5). Anything new pushed into an
  instance must go through `Instance.files`/`nics` so the fingerprint sees it. The spec is taken from `topology.yml` before
  wan-core's files are merged with live link state, so `link` edits never count as changes.
- `incus` subprocesses get stdin `/dev/null` (`incus()`): some commands read YAML from a non-tty stdin and hang.
- Routers are configured only by generated files pushed before first boot; their boot script logs to
  `/var/log/opsforge.log`. Change `ROUTER_BUILD`/`NODE_BUILD` → bump `ROUTER_IMAGE`/`NODE_IMAGE`'s suffix so `up`
  rebuilds it; `opsforge gc` then deletes the old one.
- Split of ownership: opsforge/render owns addressing, firewalls, sshd host keys and bastion forwarding (pushed
  before boot, so Ansible can connect at all); Ansible owns services and OS config. Ansible never touches wan-core.
- SSH path: host → `incus exec wan-core -- nc` → gateway public IP → `ProxyJump` → node. Unshaped (wan-core's
  own traffic). Stale `ControlMaster` sockets in `.opsforge/ssh/` can keep old sshd settings: `ssh -F
  .opsforge/ssh/config -O exit <host>`. Sockets are `cm-%n` (the alias): `%C` overflowed the 108-byte socket path.
- VPN (Phase 3) is rendered like the rest of router config, not by Ansible: `wg-<peer>` interfaces (UDP port
  `51820 + peer's index` in `topology.yml`'s sites), `/etc/opsforge/wg/*.conf`, `/etc/bird.conf`. Only the site
  listed first has the peer's `Endpoint`: two initiating sides collide and stall for up to ~40 s at boot. Keys:
  `.opsforge/wg/<site>.pem` (openssl X25519). `render.plan()` without keys renders placeholders (tests, `render`);
  commands that push to instances use `lab_plan()`.
- K3s (Phase 4): nodes with a `k3s-*` role get profile `k3s-node` (unprivileged, nesting, `/dev/kmsg`, modules
  loaded by Incus); keep it unprivileged. Ansible role `k3s` installs the binary from `.opsforge/k3s/` (no
  install script), configures `/etc/rancher/k3s/{config,registries}.yaml` + `flannel.json`; server manifests go in
  `/var/lib/rancher/k3s/server/manifests/opsforge-*` (K3s applies them). Flannel's `Backend.MTU` is the underlay
  MTU (flannel subtracts 50 itself) and an existing `flannel.1` is never resized. Spread constraints act only at
  scheduling: deploy spread workloads after all nodes are Ready, and avoid `minDomains` with `nodeTaintsPolicy:
  Honor` (blocks rescheduling during a partition). `opsforge kubectl` = host kubectl + forward to 127.0.0.1:6443
  (`K3S_API_PORT` ↔ `k3s_api_port`); `verify` reads the demo by `DEMO_NAMESPACE`/`DEMO_APP`.
- Image cache `opsforge-cache` (zot, `10.99.0.2` on incusbr0, reached by the lab at `203.0.113.2:5000` via
  wan-core DNAT) is **not** a lab instance: no role tag, no profile; `down` keeps it, `down --purge` deletes it.
  zot needs `http.compat: ["docker2s2"]` or Docker-format images bypass it silently (containerd falls back).
- Faults (`partition`, `degrade`, `mtu`, `flap`) store the live link state from before the first fault in
  `wan-core:/etc/opsforge/pre-fault.json`; `heal` restores it. `link` edits are not faults (kept until `--reset`).
  A link's `mtu` is a silent black hole (nft table `opsforge_mtu` on wan-core, rendered in `links.sh`).
- Monitoring (Phase 5): `mon` scrapes everything at private addresses over the VPN; gateways' firewalls (render)
  accept 9100/9115 from it, so it needs `interconnect: vpn`. Scrape config `ansible/roles/monitoring/templates/
  scrape.yml.j2`; dashboards are JSON in `files/dashboards` (provisioned, read-only in the UI: edit the files).
  VictoriaMetrics needs `-search.latencyOffset=0s` or the latest 30 s are invisible to queries. Grafana's .deb is
  cached in `.opsforge/cache/` (its CDN is slow). In Jinja, build host lists with `+`, never `union` (set order
  changes between runs, so templates churn and break `changed=0`).
- CI (Phase 7): a node with `role: ci` is the opt-in (one at most; needs a k3s-server and `interconnect: vpn`). The
  role seeds Gitea's `webapp` and `deploy` repos from `roles/ci/files/webapp` and `templates/deploy` **only while they
  are empty**: afterwards Gitea is the source of truth, so change the live deploy repo with a commit (Flux applies
  it), not by editing the templates. Workflows run in host mode (`runs-on: lab`): no `uses:` actions (they need Node
  and github.com); topology-dependent values are Actions variables set by Ansible (`ci_variables`), the deploy push
  uses user `ci-bot`'s password as a secret. buildah needs `--isolation chroot --network host` and `netavark`
  installed; base images come through the zot cache (`registries.conf.d/50-opsforge.conf`). Gitea writes to
  `app.ini` any secret it lacks (fails, file is read-only): every secret incl. `oauth2.JWT_SECRET` comes from
  `.opsforge/ci/`. Spread constraints of rolled-out workloads need `matchLabelKeys: [pod-template-hash]`, or a
  rollout piles new pods where old ones are being removed. Gitea and Grafana both use port 3000: forward one with
  `--local` (the scenario uses `forward ci:3000 --local 13000`). Ports `CI_GITEA_PORT`/`CI_REGISTRY_PORT` ↔
  `ci_gitea_port`/`ci_registry_port`; the k3s role's `k3s_gitops_url` repeats the port and repo names.
- Node exporter (Debian) pulls in `prometheus-node-exporter-collectors`; its apt timer (a Python apt-cache load every
  15 min) is masked: it tipped mon past 512 MiB into a thrash during a provision.
- Multi-cluster (Phase 8): everything K3s is keyed by cluster: `render.k3s_clusters()` (server, nodes, sites,
  `api_port` = 6443 + index) → inventory `lab_clusters`, per-node `lab_cluster`; role vars `k3s_cluster`,
  `k3s_server_host`, `k3s_cluster_nodes`. Never use `groups['k3s_server'][0]` as "the" server. `opsforge kubectl
  --cluster X` (before kubectl's args), `.opsforge/kubeconfig-<cluster>`. A node's K3s role/cluster change makes `up`
  recreate it (`k3s_identity_changed`). Skupper: `ansible/roles/k3s/tasks/skupper.yml` (only with >1 cluster); the
  release manifest's controller env is edited with `regex_replace` (plain `replace` with `'\n'` never matches in
  Ansible); links created by name `link-<peer>-*`. Connector `host:` must be an FQDN with a trailing dot: otherwise
  the lookup walks the nodes' `*.lab` search domains and a partitioned site's zone stalls every new connection by
  seconds. Servers in multi-cluster need 2 GiB (≈1.2 GiB anon each; 1.5 GiB thrashed). `verify --mem/--disk`
  defaults are per layout (`MEM_CEILING_MIB`/`DISK_CEILING_GIB` dicts, `scenario.layout()`).
- Geo-aware DNS (Phase 9): `render.geo_targets()` → per-gateway inventory `lab_geo` (ordered site, address, probe
  URL) → `/etc/opsforge/geo.conf`; `ansible/roles/dns/files/opsforge-geo` (POSIX sh: gateways are Alpine/busybox,
  no bash; listed in the Makefile's `SHELL_SCRIPTS`) writes dnsmasq's `addn-hosts` file and SIGHUPs dnsmasq. Gateways
  do no hairpin NAT, so the own site is answered with the ingress node's VPC address. Alpine has no `/usr/local/sbin`.
  The site name `global` is reserved (the zone).
- API contract (Phase 11): OpsForge's machine interface is `contract/` (owner: `toolchain.schema.json`,
  `openapi.yaml`, `golden/` written by pytest: `OPSFORGE_UPDATE_GOLDEN=1 python3 -m pytest tests/test_api.py
  tests/test_apiserver.py`, review the diff; rules in `contract/README.md`), served by `opsforge api serve` and as
  `opsforge api <cmd> --json` (`lab/contract.py`: `CONTRACT`, `CONTRACT_MINOR`, input checks, `${ns}`, `step_errors`;
  golden: `OPSFORGE_UPDATE_GOLDEN=1 python3 -m pytest tests/`).
  Its client is OpsForge Academy (repo `opsforge-academy`, possibly on another machine), which
  pins a copy fetched from this repository's git and must never need this checkout: anything it needs is a contract change. Additive = bump
  `CONTRACT_MINOR` + a row in contract/README.md's table; breaking = major (`v1.0.0` is released: a new major). Inputs strict,
  outputs open; `api version` = `{contract, minor, opsforge}` (`VERSION` in `opsforge`). `validate-steps` is how
  Academy's compiler checks pack steps. Lab steps arrive as data (Academy's packs): checks only observe
  (`scenario.FAULT_STEPS` refused in probes and actions, and in a sandbox's setup unless it declares
  `requires.faults`), finishing always runs teardown + heal, and a teardown must leave `verify` green. Golden:
  `run.golden`, `probe.{passed,failed}`, `heal`, `job`, `sandbox` (timings, ids and times fixed).
- Sandboxes (`lab/sandboxes.py`, split step 7): a client's lab work only happens in one. `Sandboxes` holds the
  records (`<data>/sandboxes/<id>.json`, steps included) and the state machine (creating → ready|failed; resetting;
  deleting; `dirty` = its lab side may exist); the lab side is the CLI's `sandbox_up`/`sandbox_down`/`sandbox_probe`/
  `sandbox_action` over `lab_run(place=...)` (a place = `{sandbox, namespace, workdir}`). Requirements are checked
  by `sandboxes.unmet` against `lab_facts()` (needs: vpn = `interconnect: vpn`, k3s = a cluster, monitoring/ci =
  those roles). A failed setup is cleaned up at once; delete hangs up the sandbox's terminals (`opened`/`closed`
  pgids), runs teardown, deletes `sb-<id>` (labelled `managed-by=opsforge-api` and `opsforge.lab/sandbox=<id>`),
  heals when `requires.faults`, removes the workspace and the record. Faults or cluster_changes = runs alone.
  Records that were creating/resetting/deleting when the API died load as deleting with `used=0`: the next `reap()`
  deletes them. `serve` locks `<data>/sandboxes/.serving`; `opsforge api sandbox delete` refuses while it is held.
  Host steps (all, scenarios too) have `lab/bin` (`opsforge` symlink) on the PATH; in a sandbox they run in its
  workspace with `OPSFORGE_NAMESPACE` set, which `cmd_kubectl` turns into a default `--namespace` (later `-n`/`-A`
  win, checked live). Tests: `tests/test_sandboxes.py` (the `lab` fixture of test_apiserver fakes lab_facts,
  run_in and heal_links; `sandboxes.now` is the clock).
- OpsForge HTTP API (`lab/apiserver.py`, split steps 4 and 7): every route is in `contract/openapi.yaml` and
  `apiserver.ROUTES` (a test compares them, and the token requirement); bodies are `toolchain.schema.json` documents
  (inputs through `api_input`, so CLI and HTTP refuse the same things). Lab work is a job (one at a time; `lab_run`'s
  `lines` is the live log; a job carries its `sandbox`). `ApiError.extra` adds problem fields. Workspace paths are opened component by component with `O_NOFOLLOW` from the
  workspace's folder (Python has no `os.Root`): never `open(base / path)`. The terminal spawns bash with `subprocess`
  + `setsid --ctty` (never `pty.fork` in the threaded server). Every route but `/v1/version` needs the token; requests
  with an Origin are refused. Tests: `tests/test_apiserver.py` (real server in a thread, `STATE` in tmp_path).
- Scenarios: `${node:<site>}`, `${server:<site>}`, `${cluster:<site>}` resolve per layout (never hard-code `b-w1`);
  `layout: stretched|multi-cluster` skips a scenario on the other layout.
- Scenario files: step keys must not be YAML 1.1 booleans (`on`, `yes`, ...): `run` takes `host:`, not `on:`.
- Gateways' memory limit is 128 MiB (Ansible's Python OOMs at 64); limits are ceilings, idle use is ~5 MiB anon.
- Ansible `copy` content can't use `{{ ansible_managed }}` (templates only); use the literal "Managed by Ansible"
  header. Lint: ansible-lint `production` profile must pass (`make check`).
- Environments (Phase 12, step 1): the active topology is `topology_path()`, read at each call (`api serve` follows
  `env apply`): `OPSFORGE_TOPOLOGY`, else `.opsforge/environment.yml`, else `topology.yml`; never cache it in a
  module constant. `env apply FILE` records the document there (refused while `OPSFORGE_TOPOLOGY` is set), runs `up`,
  removes K3s nodes whose instances left (`stale_k3s_nodes`), then `provision` (`--no-provision`); `env plan FILE` is
  `up`'s decisions without acting (`plan_changes`); `env show`. One site is a valid document. Tests never see an
  applied environment (conftest's autouse `repo_topology`); every `topologies/*.yml` must validate.
  Step 3 (contract minor 1): `apply_environment(doc, text, provision, log)` is the one way to reshape (env apply,
  sandboxes, the step); the schema is `contract/environment.schema.json` (`SCHEMA`). A sandbox with
  `environment` runs alone, needs no running lab and carries the document in its record and `place`. The
  `environment` step is a merge patch (`scenario.merge_patch`, `ENVIRONMENT_STEPS`, `DOCUMENT_KEYS` = the schema's
  properties): `contract.step_errors(sets, topology_errors)` refuses it in a set without `environment` (probes never
  get one) and checks each patched document in order; `ScenarioRun` keeps `self.topo` on the patched document.
- Programs (contract minor 2): step `program` (`scenario.STEPS`, `program_errors`; flat file names
  `PROGRAM_FILE`) runs in `run_program`: `program_files` (workspace, `O_NOFOLLOW`, 512 KiB), `program_manifest` (a
  ConfigMap, the `opsforge-programs` NetworkPolicy, the pod: non-root 65534, read-only root, `/tmp` emptyDir, no
  token, limits from `render.RUNTIMES`), `kubectl apply` on the first cluster's server, `program_wait` (time from the
  container's start; pull allowance `PROGRAM_START_TIMEOUT`), logs, then the pod and ConfigMap deleted. It needs a
  sandbox namespace (`OPSFORGE_NAMESPACE`). Named outputs go to `ScenarioRun.outputs` → `lab_run(outputs=)` →
  `runOutput.outputs` (actions and `api run`). Runtimes: document key `runtimes` (needs a k3s-server) → inventory
  `lab_runtime_images` → the k3s role pulls them with `crictl` (through the cache); `sandboxes.unmet` checks
  `requires.runtimes`. A new runtime = an entry in `RUNTIMES` + the schema enums (environment, `requires`) + a minor.
- Live link state is `wan-core:/etc/opsforge/links.json`; `verify` checks against it, not `topology.yml`.
  `link --save` edits the link's single line in `topology.yml` by regex, so keep each link on one flow-style line.
- Memory budget = anon + kernel from `memory.stat` (`verify --mem`), never Incus' usage figure (includes page cache).
- Services on routers start before `opsforge.start` assigns addresses: bind dynamically (dnsmasq `bind-dynamic`).
- Never capture output (pipes) from `ssh -f`: it and its ProxyJump child keep stderr open after backgrounding,
  so `subprocess.run(capture_output=True)` hangs. `start_forward` writes stderr to a temp file instead.
- Killing a provision run leaves ControlMaster sockets in `~/.ansible/cp/` and `.opsforge/ssh/cm-*`; after
  restarting an instance they hang the next run: kill those ssh processes and delete the sockets.
- Values duplicated between files must stay in sync: modules (`lab/host/modules-load.conf` ↔ `REQUIRED_MODULES`),
  sysctls (`lab/host/sysctl.conf` ↔ `REQUIRED_SYSCTLS`), the KSM NodePort (`k3s_kube_state_metrics_node_port` ↔
  `monitoring_ksm_node_port`), exporter ports (`render.NODE_EXPORTER_PORT`/`BLACKBOX_PORT` ↔ `monitoring_*_port`),
  VictoriaMetrics/Grafana ports (`VM_PORT`/`GRAFANA_PORT` ↔ `monitoring_vm_port`/`monitoring_grafana_port`).
- Shell: bash, `set -euo pipefail`, tabs, must pass shellcheck. YAML must pass `yamllint` (`.yamllint`).
- After finishing a phase: tick it in `docs/PLAN.md`, record a measured RAM snapshot, update these CLAUDE.md files.
- Commit messages: `feat(<scope>): <message>`. Default branch: `master`.

## Verify

```bash
make check            # lint + topology validation (needs host-setup's dev tools)
./opsforge preflight  # host readiness
./opsforge smoke      # Phase 0 acceptance: container boots, gets IP, reaches the internet
./opsforge up && ./opsforge provision && ./opsforge verify   # Phases 1-2 acceptance (--quick skips iperf3)
./opsforge provision   # again: must report changed=0 on every host
./opsforge kubectl get nodes   # Phase 4: K3s from the host (verify also checks nodes, spread and per-site ingress)
./opsforge scenario --list     # Phase 6: every scenario must pass (./opsforge scenario <name>)
./opsforge scenario ci-rollout # Phase 7: a push builds, pushes and rolls out to every site
export OPSFORGE_TOPOLOGY=topologies/multi-cluster.yml   # Phase 8: down, up, provision, verify, then:
./opsforge scenario cluster-failover   # the serving cluster is lost; the service survives
./opsforge api serve   # Phase 11: OpsForge's API on 127.0.0.1:8091 (token .opsforge/api-token)
#   for a client on another machine: --host <addr> --tls-cert lab.pem --tls-key lab.key (TLS required off loopback)
```
