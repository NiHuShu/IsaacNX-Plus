#!/usr/bin/env python3
"""Exercise the Switch input-mode check without an executable or game files."""
from pathlib import Path
import subprocess
import tempfile

NATIVE = Path(__file__).resolve().parents[1] / "host/native"

HOST = """
#include <stdint.h>

#define ISAAC_GUEST_LIMIT_VA 0x01000000u
extern uint8_t *recomp_mem_base;

static inline uint32_t isaac_r32(uint32_t addr) {
    return *(const uint32_t *)(recomp_mem_base + addr);
}

static inline uint8_t isaac_r8(uint32_t addr) {
    return recomp_mem_base[addr];
}
"""

TEST = """
#include <assert.h>
#include "isaac_host.h"

#define GAME_PTR 0x00c994f8u
#define MANAGER_PTR 0x00c9a094u
#define GAME 0x1000u
#define MANAGER 0x30000u

static uint32_t memory[ISAAC_GUEST_LIMIT_VA / 4];
uint8_t *recomp_mem_base;
int isaac_native_gameplay_input(void);
void isaac_input_set_poll_hook(int (*fn)(int, int32_t *)) { (void)fn; }

static void set(uint32_t addr, uint32_t value) {
    memory[addr / 4] = value;
}

int main(void) {
    assert(!isaac_native_gameplay_input());
    recomp_mem_base = (uint8_t *)memory;
    assert(!isaac_native_gameplay_input());
    set(GAME_PTR, GAME);
    set(MANAGER_PTR, MANAGER);
    set(MANAGER + 8, 1);
    assert(!isaac_native_gameplay_input());
    set(MANAGER + 8, 2);
    assert(isaac_native_gameplay_input());

    /* A temporary simulation pause must never cause menu button mapping. */
    set(GAME + 0x26504u, 90);
    set(GAME + 0x26508u, 1200);
    assert(isaac_native_gameplay_input());
    set(GAME + 0x23a7cu, 1);
    assert(!isaac_native_gameplay_input());
    set(GAME + 0x23a7cu, 0);
    assert(isaac_native_gameplay_input());

    set(GAME + 0x1d520u, 1);
    assert(!isaac_native_gameplay_input());
    set(GAME + 0x1d520u, 0);
    set(GAME + 0x1b83cu, 1);
    assert(!isaac_native_gameplay_input());
    set(GAME + 0x1b83cu, 0);
    recomp_mem_base[GAME + 0x25964u] = 1;
    assert(!isaac_native_gameplay_input());
    recomp_mem_base[GAME + 0x25964u] = 0;
    assert(isaac_native_gameplay_input());

    set(GAME_PTR, ISAAC_GUEST_LIMIT_VA);
    assert(!isaac_native_gameplay_input());
    return 0;
}
"""


def main():
    with tempfile.TemporaryDirectory() as directory:
        case = Path(directory)
        (case / "isaac_host.h").write_text(HOST)
        (case / "test.c").write_text(TEST)
        exe = case / "test"
        subprocess.run(["cc", "-std=gnu11", "-Wall", "-Wextra", "-Werror",
                        "-I", directory, str(NATIVE / "native_input.c"), str(case / "test.c"),
                        "-o", str(exe)], check=True)
        subprocess.run([str(exe)], check=True)
    print("Switch input mode checks passed")


if __name__ == "__main__":
    main()
