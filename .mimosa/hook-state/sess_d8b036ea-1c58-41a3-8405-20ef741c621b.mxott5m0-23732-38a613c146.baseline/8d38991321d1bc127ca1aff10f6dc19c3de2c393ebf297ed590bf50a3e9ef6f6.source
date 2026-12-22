#!/usr/bin/env bash
# Тестовый запуск сервера со сборкой: ставит Forge, качает серверные моды, запускает до "Done" и
# останавливает. Лог: <папка>/logs/latest.log. Использование: test-server.sh <папка> [таймаут_сек]
# TEST_COMMANDS=<файл> — команды консоли, которые выполнить после запуска (строка «#sleep N» — пауза).
# EXTRA_SERVER_SCRIPTS=<папка> — тестовые KubeJS-скрипты (например scripts/tests), только для этого запуска.
# EXTRA_MODS=<папка> — дополнительные jar (свой мод до включения в сборку), только для этого запуска.
# EXTRA_CONFIG=<папка> — файлы, которые кладутся в config/ поверх конфигов сборки (например ускоренный конфиг для нагрузочного теста).
# SERVER_JVM_EXTRA="..." — доп. аргументы JVM сервера (например JFR для профиля: -XX:StartFlightRecording=filename=/path/x.jfr,settings=profile).
# SERVER_XMX=8G — куча сервера (по умолчанию 8G).
# EXCLUDE_MODS="worldedit ..." — убрать jar с такими началами имён только на этот запуск (как у клиента без необязательных модов).
set -eu
dir="$1"; tmo="${2:-900}"
root="$(cd "$(dirname "$0")/.." && pwd)"
forge="$(sed -n 's/^forge = "\(.*\)"/\1/p' "$root/pack/pack.toml")"
python3 "$root/scripts/check-pack-version.py"
python3 "$root/scripts/check-pack-index.py"
mkdir -p "$dir" && cd "$dir"
if [ ! -f run.sh ]; then
  curl -sSLo forge-installer.jar "https://maven.minecraftforge.net/net/minecraftforge/forge/1.20.1-$forge/forge-1.20.1-$forge-installer.jar"
  java -jar forge-installer.jar --installServer >/dev/null
fi
python3 "$root/scripts/fetch-mods.py" server mods | grep -v '^got' || true
[ -n "${EXTRA_MODS:-}" ] && cp "$EXTRA_MODS"/*.jar mods/
for m in ${EXCLUDE_MODS:-}; do rm -f mods/"$m"*.jar; done
# конфиги сборки поверх сгенерированных
for d in config defaultconfigs kubejs; do [ -d "$root/pack/$d" ] && mkdir -p "$d" && cp -r "$root/pack/$d/." "$d/"; done
python3 "$root/scripts/fetch-config-files.py" .   # модели YSM и др. файлы по url из config/**/*.pw.toml
[ -n "${EXTRA_SERVER_SCRIPTS:-}" ] && mkdir -p kubejs/server_scripts && cp "$EXTRA_SERVER_SCRIPTS"/*.js kubejs/server_scripts/
[ -n "${EXTRA_CONFIG:-}" ] && cp -r "$EXTRA_CONFIG"/. config/
echo eula=true > eula.txt
[ -f server.properties ] || printf 'online-mode=false\nlevel-seed=12345\nmax-tick-time=-1\n' > server.properties   # max-tick-time=-1: WorldEdit на старте делает тик >60 с, иначе сторож убивает сервер (docs/hosting.md)
# Aikar's flags (8G heap, <12GB вариант): меньше длительность GC-пауз — второй источник фризов (см. compat.md «Aikar flags»)
cat > user_jvm_args.txt <<'JVMFLAGS'
-XX:+UseG1GC
-XX:+ParallelRefProcEnabled
-XX:MaxGCPauseMillis=200
-XX:+UnlockExperimentalVMOptions
-XX:+DisableExplicitGC
-XX:G1NewSizePercent=40
-XX:G1MaxNewSizePercent=50
-XX:G1HeapRegionSize=16M
-XX:G1ReservePercent=15
-XX:G1HeapWastePercent=5
-XX:G1MixedGCCountTarget=4
-XX:InitiatingHeapOccupancyPercent=15
-XX:G1MixedGCLiveThresholdPercent=90
-XX:G1RSetUpdatingPauseTimePercent=5
-XX:SurvivorRatio=32
-XX:+PerfDisableSharedMem
-XX:MaxTenuringThreshold=1
JVMFLAGS
echo "-Xms${SERVER_XMX:-8G} -Xmx${SERVER_XMX:-8G} ${SERVER_JVM_EXTRA:-}" >> user_jvm_args.txt
rm -rf crash-reports
rm -f logs/latest.log
# "stop" отправляем, как только сервер написал Done; выходим сразу, если сервер упал
mkfifo -m 600 .stdin 2>/dev/null || true
# Windows: run.sh собирает unix-только classpath (разделитель ":") — java.exe падает на InvalidPathException;
# запускаем run.bat (win_args.txt). stdin — только через cat: java.exe не читает дескриптор fifo напрямую (поток
# консоли падает с «Неверный дескриптор», команды и stop не доходят, сервер в конце убивает timeout); cat держит fifo
# и отдаёт строки обычным pipe / on Windows use run.bat (win_args.txt) and feed stdin through cat, not the fifo itself
case "$(uname -s)" in
  MINGW*|MSYS*|CYGWIN*) cat .stdin | timeout "$tmo" cmd //c run.bat nogui > console.log 2>&1 & pid=$! ;;
  *) timeout "$tmo" ./run.sh nogui < .stdin > console.log 2>&1 & pid=$! ;;
esac
exec 3>.stdin
last=0; still=0
while kill -0 $pid 2>/dev/null; do
  # лог не растёт 3 минуты — сервер мёртв или завис
  size=$(stat -c %s logs/latest.log 2>/dev/null || echo 0)
  if [ "$size" = "$last" ]; then still=$((still+5)); else still=0; last=$size; fi
  if [ $still -ge 180 ]; then echo "log stalled"; pkill -9 -f "args.txt" || true; break; fi
  if grep -qs 'Done (' logs/latest.log; then
    # проверочные команды консоли (по одной в строке), затем stop
    # паузы — по 5 с с проверкой, что сервер жив: иначе этот скрипт отправил бы stop в FIFO следующего запуска
    [ -n "${TEST_COMMANDS:-}" ] && { while read -r c; do case "$c" in "#sleep "*) n="${c#\#sleep }"; while [ "$n" -gt 0 ] && kill -0 $pid 2>/dev/null; do sleep 5; n=$((n-5)); done ;; ''|\#*) ;; *) echo "$c" >&3; sleep 2 ;; esac; kill -0 $pid 2>/dev/null || break; done < "$TEST_COMMANDS"; sleep 5; }
    kill -0 $pid 2>/dev/null && echo stop >&3; break
  fi
  # после падения сторонние потоки могут держать JVM живой — добиваем
  if grep -qs 'Failed to start the minecraft server\|Crash report saved\|crash report has been saved' logs/latest.log; then sleep 5; pkill -9 -f "args.txt" || true; break; fi
  sleep 5
done
rc=0; wait $pid || rc=$?; exec 3>&-
echo "server exit code: $rc"   # mm-autoupdate (mode = on_start) после обновления выходит с кодом 0 до Done
# битый мод-файл — Forge пишет предупреждение и стартует сервер БЕЗ модов, поэтому это провал
if grep -q 'Mods loaded with [0-9]* warnings' logs/latest.log; then grep 'is not a valid mod file\|ServerModLoader' logs/latest.log; echo "SERVER FAILED: mod loading warnings"; exit 1; fi
# падение уже после Done (например, при загрузке первых чанков) — тоже провал, хотя строка Done в логе есть
if ls crash-reports/*.txt >/dev/null 2>&1; then echo "SERVER FAILED: crash after start: $(ls crash-reports)"; grep -m1 -A1 '^Description' crash-reports/*.txt; exit 1; fi
if grep -q 'Done (' logs/latest.log; then echo "SERVER OK: $(grep -o 'Done ([^)]*)' logs/latest.log)"; else echo "SERVER FAILED"; exit 1; fi
