"""Read the candidate through Git, using the base branch contract after bootstrap."""
import json
import os
import pathlib
import subprocess
import tempfile


def git(*args):
    return subprocess.check_output(["git", *args])


def require(ok, message):
    if not ok:
        raise AssertionError(message)


base = os.environ["BASE"]
changed = git("diff", "--name-only", "-z", base, "HEAD").decode().split("\0")[:-1]
require(changed, "Empty candidate")
fixture = json.loads(git("show", "HEAD:.github/vqe/fixture.json"))
require(fixture == {"sequence": [1, 2, 3]}, "ORDER-01: unexpected update sequence")
print("ORDER-01 passed", flush=True)
if all(path.endswith(".md") for path in changed):
    for path in changed:
        if subprocess.run(["git", "cat-file", "-e", "HEAD:" + path]).returncode == 0:
            require(git("show", "HEAD:" + path).decode().strip(), "DOC-01: empty document")
    print("DOC-01 passed")
else:
    # Test the actual JUCE configuration consumed by the host. No DAW required.
    with tempfile.TemporaryDirectory() as tmp:
        binary = pathlib.Path(tmp) / "layout"
        test = r"""
#include <iostream>
#include <string_view>
#include "JuceLibraryCode/JucePluginDefines.h"
static_assert(!JucePlugin_IsSynth && !JucePlugin_IsMidiEffect);
static_assert(!JucePlugin_WantsMidiInput && !JucePlugin_ProducesMidiOutput);
static_assert(std::string_view(JucePlugin_Name) == "NatUreKickZ");
static_assert(JucePlugin_PluginCode == 0x43475054);
constexpr int pairs[][2] = { JucePlugin_PreferredChannelConfigurations };
static_assert(sizeof(pairs)/sizeof(pairs[0]) == 2);
int main() {
    for (int in=0; in<=4; ++in) for (int out=0; out<=4; ++out) {
        bool expected = (in==out && (out==1 || out==2));
        int matches = 0;
        for (auto &p : pairs) if (p[0]==in && p[1]==out) ++matches;
        if (matches != int(expected)) return 1;
    }
    std::cout << "LAYOUT-01:25\n";
}
"""
        subprocess.run(["g++", "-std=c++17", "-I.", "-x", "c++", "-", "-o", binary],
                       input=test.encode(), check=True, timeout=60)
        require(subprocess.check_output([binary], timeout=10) == b"LAYOUT-01:25\n",
                "LAYOUT-01: incomplete matrix")
        print("PRODUCT-01 passed: plugin identity, MIDI flags and 25 channel combinations")
