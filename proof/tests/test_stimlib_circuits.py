"""The circuits built by proof/checks/stimlib.py are pinned by the SHA-256 of their text.

Every Stim-based machine check (stim_columns, multiround_stim, reduction,
reduction_d9) rests on these circuits, so a change of the builder must not
change a single instruction.  The 40 cases cover both builders and every
option: sector, round order (sub-rounds, whole-gadget orders, CNOT-level
interleavings), idle noise, reversed and flagless Z-check gadgets, noiseless
circuits, and all four codes.

Run with:  python -m pytest proof/tests
Print the digests of the current builder with:  python proof/tests/test_stimlib_circuits.py
"""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import pytest

# Needed when this file is run as a script (see above); under pytest, conftest.py has done it already.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "checks"))

import stimlib  # noqa: E402

SCHEDULE_A = ((0, 1, 2, 3, 4, 5, 6, 7), "D1DDD1DDD2D2")
SCHEDULE_B = ((3, 0, 6, 1, 7, 4, 2, 5), "1D2DD1DDD2DD")
NO_SCHEDULE = (None, None)          # D3 has no weight-8 check

ONE_ROUND_CASES = [
    (3, NO_SCHEDULE, dict(sector="X", order="XZ")),
    (3, NO_SCHEDULE, dict(sector="Z", order="ZX")),
    (3, NO_SCHEDULE, dict(sector="X", order="alt", idle=True)),
    (3, NO_SCHEDULE, dict(sector="Z", order="perm", seed=3, zrev=True)),
    (3, NO_SCHEDULE, dict(sector="X", order="random", seed=4, idle=True)),
    (3, NO_SCHEDULE, dict(sector="X", p=0)),
    (5, SCHEDULE_A, dict(sector="X", order="XZ")),
    (5, SCHEDULE_A, dict(sector="Z", order="XZ")),
    (5, SCHEDULE_B, dict(sector="Z", order="ZX", zrev=True)),
    (5, SCHEDULE_B, dict(sector="X", order="alt", z_flags=False)),
    (5, SCHEDULE_A, dict(sector="X", order="perm", seed=7, data_noise=False)),
    (5, SCHEDULE_B, dict(sector="Z", order="random", seed=11, idle=True)),
    (5, SCHEDULE_A, dict(sector="X", order="pair", pair=(7, 3, 5))),
    (5, SCHEDULE_A, dict(sector="X", x_gadgets_only=True)),
    (5, SCHEDULE_B, dict(sector="X", x_gadgets_only=True, data_noise=False)),
    (5, SCHEDULE_A, dict(sector="X", order="XZ", p=0)),
    (5, SCHEDULE_B, dict(sector="Z", order="random", seed=2, idle=True, zrev=True, data_noise=False)),
    (7, SCHEDULE_A, dict(sector="X", order="XZ")),
    (7, SCHEDULE_B, dict(sector="Z", order="ZX", zrev=True)),
    (7, SCHEDULE_A, dict(sector="X", order="random", seed=5, idle=True)),
    (7, SCHEDULE_B, dict(sector="X", order="alt", z_flags=False, data_noise=False)),
    (9, SCHEDULE_A, dict(sector="X", order="XZ")),
    (9, SCHEDULE_B, dict(sector="Z", order="perm", seed=9)),
    (9, SCHEDULE_B, dict(sector="X", order="XZ", idle=True)),
]

MEMORY_CASES = [
    (3, NO_SCHEDULE, 1, dict(order="XZ")),
    (3, NO_SCHEDULE, 2, dict(order="ZX")),
    (3, NO_SCHEDULE, 3, dict(order="alt")),
    (3, NO_SCHEDULE, 2, dict(order="pair", pair=(2, 1, 3), p=0)),
    (3, NO_SCHEDULE, 2, dict(order="random", seed=1, p=0)),
    (3, NO_SCHEDULE, 2, dict(order="perm", seed=12, idle=True)),
    (5, SCHEDULE_A, 1, dict(order="XZ")),
    (5, SCHEDULE_A, 2, dict(order="ZX", idle=True)),
    (5, SCHEDULE_B, 2, dict(order="XZ", zrev=True)),
    (5, SCHEDULE_B, 1, dict(order="ZX", z_flags=False)),
    (5, SCHEDULE_A, 2, dict(order="alt")),
    (5, SCHEDULE_B, 2, dict(order="perm", seed=21)),
    (5, SCHEDULE_A, 2, dict(order="pair", pair=(7, 2, 4))),
    (5, SCHEDULE_A, 1, dict(order="pair", pair=(7, 5, 12), p=0)),
    (5, SCHEDULE_B, 2, dict(order="random", seed=3, p=0)),
    (5, SCHEDULE_A, 3, dict(order="XZ", round_data_noise=False)),
]

# SHA-256 of str(circuit), recorded from the builder at commit 7b9b4ef (one stim.Circuit.append per instruction).
EXPECTED = {
    "one_round_00": "9f4c1283ba4502b98f141c3dc036efdfdbcd661882bd37ecf160bf143f852d44",
    "one_round_01": "86cda46f8bded61cc7b9b89a1b2d081321eb56789bb50190971cf1db33b80e31",
    "one_round_02": "6e39889ed969e14606941adccec20bb4c947069f1e6fa93f6a16cc889f19165d",
    "one_round_03": "7c9fc186ca4d2fe4f19cd48edae013f308015a6db685d13237fc21a0473b2941",
    "one_round_04": "512a70f1f0f34f2e3c48f8efd54ab95bc70bc8a427ff404bb09e29a3bbbd57c1",
    "one_round_05": "d4b96531f1b79339db94340969f1b1a7eaff381b99410d37140d1ce0f2bbce6f",
    "one_round_06": "4885b4b7c903633c9ba40a3f6401f5ab9fbf0fa049ef0b6351b6330611b9d1d8",
    "one_round_07": "5e94f96bc53e4651e857bfb115c2d0fb83d336e3a24f1675f83218e3a1d31e87",
    "one_round_08": "0ad79d5b3a5add96cccba768ab579d7499a976d58f21a8897378d8abcc0ce33c",
    "one_round_09": "b8d68a2c06d4ec68d6b2f3fc7b9f91a7ef83533cf076930d46c775bb8c4d333e",
    "one_round_10": "1fb190c3881638f95e1d1f2375d0935746d25966fd329cac12b45cfae1746723",
    "one_round_11": "e0756eb707ff7c6ee39e77169089d43d2e3c9a4205952c464f2e83df109a5f52",
    "one_round_12": "66036f3b2ad949ac3a11ed3f12c24b90dc6b2e7d14dedbfc7e3be37e995dea94",
    "one_round_13": "cb2ca745f196fe0a4a462da97749a9fbbc0de5679d61ba715c6878cc0cde6a23",
    "one_round_14": "f2b0c1224411f9aec92b3ee17383c94288d79bb174e1a822fd329595d5d64476",
    "one_round_15": "afc6f3483df3cb2ae774a5f7e1e63c6241972672fc531f277abe822bcb5dc504",
    "one_round_16": "6e66a02b8fa657466204e6ca01227732f05af3dabf6757dfe79ad8ec2af70118",
    "one_round_17": "8b7ea8c72ef03ebf98cb9265d6a96311036ca0b83df7aba098b1fb0dfd383960",
    "one_round_18": "5e38c7e041025ed823d4499d968ee5f6b7b469df69fc6f7b225e2f9813f272e7",
    "one_round_19": "90b6df1395ba2504075d15557d367a73c81b67c43772751767a7b468c5e53c31",
    "one_round_20": "2d6cf052ddd48f592baf030275a75e03d0f2f3d3c62cab9e66b73e0c349104f7",
    "one_round_21": "d23c6cc63a30820b2bb1681fb9f95938cfd885bbcfdc5a1980658923f35d7fec",
    "one_round_22": "5f8322ac8a8e1020438ce847e11c13087427ecf4f92f6c743c68b9b726ad2f8b",
    "one_round_23": "40532cef680dc160cd07789fc8dc002f7b06f7c2d329334d54ba1e9fa8dffd4c",
    "memory_00": "b8145110946f2e6198f9e32756792907e9e4904a11c60d17840a040cdeaaeacd",
    "memory_01": "b11b2cb2699b815ffb554ea26219ccae507db0e72e0a8f66de64d6310a3bff92",
    "memory_02": "4046396008ffbf2a1beb84675a88b68eaff7c2dd95c59dd76392f670da9ddb2f",
    "memory_03": "4ac57bd3b6e501f215866ef9c5786744640ceb0fb0cf0cc0f51f6929cfccdaf5",
    "memory_04": "8cbae56cedaaf557d4be0a2622231e418d7e324e68e2b0f04ef486c4a0d9721f",
    "memory_05": "5243151817501ace40256b45f01438d1b4c12af0eb596fd566f4ccf72f882eaa",
    "memory_06": "c89dd01d516e17a852efcf159a1404bab38a32e6e1e1225776c94f9594a168e3",
    "memory_07": "99b9fe97831a01ccb054084620f27c236fd1951ca3f35846782210ab2639c7cf",
    "memory_08": "166fae8d7e56a1d9c3fbdca3594fc1c9cdd2fcb2d40eee9e77120b165cf8ea10",
    "memory_09": "b1a8c586008d46ec4f6c4643ba85d7f0333d7b900a55947ce0d06c2ec129aa61",
    "memory_10": "86d7eff4e3c2646bdd08295dcacc4fb7117c512181d6db767713f7dac5c0a67a",
    "memory_11": "c7461f8cc6991db20f7bcdf2787c3d60b8fed6aadd0843d53bc688d76b83557e",
    "memory_12": "9e4bbcb89027534950d83596d633a3df115f5dc84b9d720a9a3b99768a019c79",
    "memory_13": "dc911f999f84162ebbb018c03e6505f3f5103d348ec37936157466940229dba9",
    "memory_14": "18789a35679670800908af733d8ae87873b840348a1304039c6ba9c04b2d50a9",
    "memory_15": "9b902346202420c2d017a2a670c8ac7be4b0c03acfb667e0368e99b6011aa902",
}


def case_digests() -> dict[str, str]:
    """{case name: SHA-256 of the circuit text} for all 40 cases."""
    out = {}
    for i, (d, (pi, seq), options) in enumerate(ONE_ROUND_CASES):
        circuit = stimlib.one_round_circuit(d, pi, seq, **options)
        out[f"one_round_{i:02d}"] = hashlib.sha256(str(circuit).encode()).hexdigest()
    for i, (d, (pi, seq), rounds, options) in enumerate(MEMORY_CASES):
        circuit, _ = stimlib.memory_circuit(d, pi, seq, rounds, **options)
        out[f"memory_{i:02d}"] = hashlib.sha256(str(circuit).encode()).hexdigest()
    return out


@pytest.fixture(scope="module")
def digests() -> dict[str, str]:
    return case_digests()


def test_forty_cases_are_pinned(digests):
    assert len(digests) == len(EXPECTED) == 40


@pytest.mark.parametrize("name", sorted(EXPECTED))
def test_circuit_text_unchanged(digests, name):
    assert digests[name] == EXPECTED[name]


if __name__ == "__main__":
    for case_name, digest in case_digests().items():
        print(f'    "{case_name}": "{digest}",')
