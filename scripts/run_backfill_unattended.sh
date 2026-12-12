#!/usr/bin/env bash
set -uo pipefail

start=2017
end=2026
max_passes=0
through=
continue_on_block=0
blocked=()
while (( $# )); do
    case "$1" in
        -ThroughMonth|--through-month)
            if (( $# < 2 )) || [[ ! $2 =~ ^20(1[7-9]|2[0-6])-(0[1-9]|1[0-2])$ ]]; then
                printf 'Expected a month YYYY-MM within 2017–2026.\n' >&2
                exit 2
            fi
            through=$2
            shift 2 ;;
        -ContinueOnBlock|--continue-on-month-block)
            continue_on_block=1
            shift ;;
        -StartYear|--start-year|-EndYear|--end-year|-MaxPasses|--max-passes)
            if (( $# < 2 )) || [[ ! $2 =~ ^(0|[1-9][0-9]{0,8})$ ]]; then
                printf 'Invalid or missing value for %s\n' "$1" >&2
                exit 2
            fi
            case "$1" in
                -StartYear|--start-year) start=$2 ;;
                -EndYear|--end-year) end=$2 ;;
                *) max_passes=$2 ;;
            esac
            shift 2 ;;
        *)
            printf 'Usage: %s [--start-year 2017] [--end-year 2026] [--through-month YYYY-MM] [--continue-on-month-block] [--max-passes 0]\n' "$0" >&2
            exit 2 ;;
    esac
done

if [[ -n $through ]]; then
    last_year=${through%-*}
    if (( last_year > end || end > 2026 )); then
        printf 'Invalid end year or through month.\n' >&2
        exit 2
    fi
    end=$last_year
fi
if (( start < 2017 || end > 2026 || start > end )); then
    printf 'Years must be ordered within 2017–2026.\n' >&2
    exit 2
fi
if ! command -v uv >/dev/null 2>&1; then
    printf 'uv was not found. Install uv and add it to PATH.\n' >&2
    exit 2
fi

cd -- "$(dirname -- "$0")/.." || exit 2
logs=data/raw/step1b/backfill_logs
mkdir -p -- "$logs" || exit 2
passes=0

for (( year = start; year <= end; year++ )); do
    log="$logs/backfill_$year.log"
    options=(--start-year "$year" --end-year "$year")
    until_month=$year-12
    if [[ -n $through && $year == "$end" ]]; then
        until_month=$through
        options+=(--through-month "$through")
    fi
    if (( continue_on_block )); then options+=(--continue-on-month-block); fi
    current_month=$(TZ=Asia/Shanghai date +%Y-%m) || exit 2
    if [[ ! $until_month < $current_month ]]; then
        printf 'Deferred %s until the natural month closes in Asia/Shanghai.\n' "$until_month" | tee -a "$log" || exit 2
        exit 75
    fi
    rate_delay=10
    while true; do
        if (( max_passes && passes >= max_passes )); then
            printf 'MaxPasses reached (%s). Restart with the same dates to resume.\n' "$passes" | tee -a "$log" || exit 2
            exit 75
        fi
        (( passes += 1 ))
        printf '%s year=%s pass=%s\n' "$(date -u +%FT%TZ)" "$year" "$passes" | tee -a "$log" || exit 2
        uv run python -B -X utf8 scripts/backfill_step1b.py "${options[@]}" \
            --max-requests 1500 --rate-limit-sec 0.35 --fetch --resume 2>&1 | tee -a "$log"
        pipeline_status=("${PIPESTATUS[@]}")
        if (( pipeline_status[1] != 0 )); then
            printf 'Backfill stopped while writing %s.\n' "$log" >&2
            exit 2
        fi
        status=${pipeline_status[0]}
        if (( status == 0 )); then break; fi
        last_line=$(tail -n 1 "$log") || exit 2
        if (( continue_on_block && status == 2 )) &&
            [[ $last_line =~ ^Step\ 1B\ unresolved\ months:\ ([0-9]{4}-[0-9]{2}(,[0-9]{4}-[0-9]{2})*)$ ]]; then
            blocked+=("${BASH_REMATCH[1]}")
            break
        fi
        if (( status != 75 )); then
            printf '\033[31mBackfill stopped for %s with exit %s. Log %s\033[0m\n' "$year" "$status" "$log" >&2
            printf 'Backfill stopped with exit %s.\n' "$status" >> "$log"
            exit "$status"
        fi
        if (( max_passes && passes >= max_passes )); then
            printf 'MaxPasses reached (%s). Restart with the same dates to resume.\n' "$passes" | tee -a "$log" || exit 2
            exit 75
        fi
        delay=10
        if [[ $last_line == 'Step 1B backfill paused (rate_limited):'* ]]; then
            delay=$rate_delay
            (( rate_delay = rate_delay < 30 ? rate_delay * 2 : 60 ))
        else
            rate_delay=10
        fi
        printf 'Paused for %s seconds before resuming %s.\n' "$delay" "$year" | tee -a "$log" || exit 2
        sleep "$delay"
    done
done
if (( ${#blocked[@]} )); then
    printf 'Pending offline verification: %s (reports/backfill_blocked_months.json)\n' "${blocked[*]}" | tee -a "$log"
    exit 2
fi
