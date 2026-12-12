"""Check credentials first. Only then resolve official contracts and probe data availability."""

import argparse
import json

from alpha_lake.backtest.protocol import research_identity
from alpha_lake.config import PROJECT_ROOT
from alpha_lake.providers.base import AuthError, ProviderError
from alpha_lake.providers.ths_financial import THSFinancial

IDENTITY = "2e08f0b5fb963e6deb9df3a1cc978901f2d8752796084fd580f9053fda758083"


def verify():
    if research_identity() != IDENTITY:
        raise RuntimeError("Frozen research identity mismatch")


def main(argv=None, *, root=PROJECT_ROOT):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--replay-only", action="store_true", help="Rebuild from local receipts without credentials")
    args = parser.parse_args(argv)
    verify()
    try:
        if args.replay_only:
            from alpha_lake.providers.ths_probe import Replay, probe
            result = probe(Replay(root), root)
            print(json.dumps({"recorded": result["requests"], "new_requests": 0, "status": result["status"]}))
            return 0 if result["status"] == "measured" else 1
        try:
            client = THSFinancial(root=root, archive_root=root / "data/raw")
        except AuthError:
            print("未配置有效的 HITHINK_FINANCE_API_KEY。请从 https://fuyao.aicubes.cn/admin/ 获取，"
                  "在项目 .env 中配置该变量后重跑。未发送请求。")
            return 2
        try:
            from alpha_lake.providers.ths_probe import probe
            result = probe(client, root)
            print(json.dumps({"requests": result["requests"], "status": result["status"]}))
            return 0 if result["status"] == "measured" else 1
        except (ProviderError, OSError, ValueError) as exc:
            # Never print transport exceptions, raw responses, headers or configuration.
            print(f"{type(exc).__name__} | stopped | data requests={client.limiter.count}")
            return 1
        finally:
            client.close()
    finally:
        verify()


if __name__ == "__main__":
    raise SystemExit(main())
