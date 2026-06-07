import time
import schedule
import config
from logger import get_logger

log = get_logger("main")


def run_cycle():
    log.info("=== cycle start ===")

    if config.ENABLE_STOCKS:
        from arms.stocks import StocksArm
        try:
            StocksArm().run()
        except Exception as e:
            log.error(f"stocks arm failed: {e}")
    else:
        log.info("stocks arm disabled")

    if config.ENABLE_CRYPTO:
        from arms.crypto import CryptoArm
        try:
            CryptoArm().run()
        except Exception as e:
            log.error(f"crypto arm failed: {e}")
    else:
        log.info("crypto arm disabled (ENABLE_CRYPTO=false)")

    log.info("=== cycle end ===")


if __name__ == "__main__":
    log.info(
        f"starting | stocks={'on' if config.ENABLE_STOCKS else 'off'} "
        f"crypto={'on' if config.ENABLE_CRYPTO else 'off'} "
        f"interval={config.POLL_INTERVAL_MINUTES}m"
    )
    run_cycle()
    schedule.every(config.POLL_INTERVAL_MINUTES).minutes.do(run_cycle)
    while True:
        schedule.run_pending()
        time.sleep(30)
