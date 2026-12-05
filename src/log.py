import logging


def setup_logging(level=logging.INFO):
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)-7s %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )
    # matplotlib logs an INFO line for every string-labelled bar; not useful
    logging.getLogger("matplotlib").setLevel(logging.WARNING)
