###############################################################################
# Created by Balint Pato on 15/05/2023.
# Copyright (c) 2023 Balint Pato. All rights reserved.
###############################################################################


import json
import os
from typing import Dict
import attr


@attr.define
class Repository:
    repository: str
    titles: Dict = {}

    def s(
        self,
        key: str,
        threshold: bool = False,
        expected_slope=5,
        multi_part=False,
        half_rounds=False,
    ):
        if not multi_part:
            folder = f"data/{self.repository}/{key}{'_th' if threshold else ''}"
            metadata = meta(folder)
            return Series(
                key=key,
                samples=[f"{folder}/samples.csv"],
                title=self.titles[key] if key in self.titles else key,
                meta=[metadata],
                expected_slope=expected_slope,
                half_rounds=half_rounds,
            )
        else:
            folders = []
            found = True
            i = 1
            while found:
                postfix = f"_{i:02d}"
                folder = (
                    f"data/{self.repository}/{key}{'_th' if threshold else ''}{postfix}"
                )
                found = os.path.exists(folder)
                if found:
                    folders.append(folder)
                i += 1
            return Series(
                key=key,
                samples=[f"{folder}/samples.csv" for folder in folders],
                title=self.titles[key] if key in self.titles else key,
                meta=[meta(folder) for folder in folders],
                expected_slope=expected_slope,
                half_rounds=half_rounds,
            )


@attr.define
class Series:
    key: str
    title: str
    samples: str
    meta: Dict
    expected_slope: int
    half_rounds: bool = False

    def empty(self) -> bool:
        return len(self.samples) == 0


def meta(folder):
    if not os.path.exists(f"{folder}/metadata.json"):
        return None

    return json.load(open(f"{folder}/metadata.json"))
