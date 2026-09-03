import os
import pickle
from pathlib import Path


class MarketDataEngine:

    def __init__(
        self,
        cache_path="engines/bstm_x/cache"
    ):

        self.cache = Path(cache_path)
        self.cache.mkdir(
            parents=True,
            exist_ok=True
        )


    def load_cache(
        self,
        name
    ):

        file = self.cache / name

        if not file.exists():
            return None

        with file.open(
            "rb"
        ) as f:

            return pickle.load(f)


    def save_cache(
        self,
        name,
        data
    ):

        file = self.cache / name

        with file.open(
            "wb"
        ) as f:

            pickle.dump(
                data,
                f
            )


    def status(self):

        return {

            "cache":
                str(self.cache),

            "ready":
                True

        }
