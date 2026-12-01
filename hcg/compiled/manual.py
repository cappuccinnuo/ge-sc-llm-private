"""Hand decisions, for files no automatic step can compile, each with its reason.

Two kinds, both written after reading the file and the compiler's error:

* ``PATCHES``: replace one exact fragment on one line of the corpus copy, keeping the
  line count; refused on a labelled line. Applied before the automatic steps and
  recorded in the overlay as ``manual`` edits.
* ``SOURCES``: for an import the automatic search cannot place, the file to use
  (another audit of the same project in DAppSCAN, a repository at a commit or tag, an
  npm release), or ``omit`` for an import whose declarations another import already
  provides. Recorded in the overlay with the flattened files' provenance.

The reason of every entry says where the file comes from or what the edit changes.
"""
SMARTBUGS = "ge-sc/data/smartbugs-wild-clean-contracts/"

PATCHES = {
    # Golem token (pragma ^0.4.4, written for solc < 0.4.10, which has no native build):
    # its internal constructor made the contract creatable only by solc of that era.
    SMARTBUGS + "0xa74476443119a942de498590fe1f2454d7d4ac0d.sol": [
        dict(line=232, old=") internal {", new=") {",
             reason="constructor visibility: 'internal' made GNTAllocation non-creatable for every "
                    "native compiler; the function body is unchanged"),
    ],
    # A NatSpec tag naming no parameter is a compile error since solc 0.4.21.
    SMARTBUGS + "0x4679fe9485980650cdd9301b8e260fcbe64e7289.sol": [
        dict(line=734, old="@param  {uint amount}", new="{uint amount}",
             reason="comment only: the doc tag @param names no parameter of calculatePrice"),
    ],
}


def apply(origin, text, labelled=()):
    """(patched text, edits) for one corpus file."""
    patches = PATCHES.get(origin, [])
    if not patches:
        return text, []
    lines = text.split("\n")
    edits = []
    for patch in patches:
        number = patch["line"]
        if number in set(labelled):
            raise ValueError("manual patch on labelled line %d of %s" % (number, origin))
        before = lines[number - 1]
        if before.count(patch["old"]) != 1:
            raise ValueError("manual patch for line %d of %s does not match" % (number, origin))
        lines[number - 1] = before.replace(patch["old"], patch["new"])
        edits.append(dict(line=number, kind="manual", before=before,
                          after_chars=len(lines[number - 1]), reason=patch["reason"]))
    return "\n".join(lines), edits


DS = "DASP-DAppSCAN-datasets/DAppSCAN-source/cleaned_SWCsource/"
_SYNTHETIX_FORK = ("the audited commit, fetched from ethereum-optimism/synthetix-optimism (a fork "
                   "network member: Synthetixio/synthetix is no longer public, so GitHub's commit "
                   "search cannot find it); the snapshot holds only the audited files")

SOURCES = {
    DS + "Iosiro-Synthetix Kaus Release Smart Contract Audit/synthetix-0bae287386fe135eb9a38a7c4e7b6a6047fcd25e/cleaned_Issuer.sol": {
        "*": dict(github="ethereum-optimism/synthetix-optimism", ref="0bae287386fe135eb9a38a7c4e7b6a6047fcd25e",
                  dir="contracts", reason=_SYNTHETIX_FORK)},
    DS + "Iosiro-Synthetix Phase 2 Smart Contract Audit/synthetix-fdd4782ebebd7b4892c8a68000f76708d5d1aa7b/cleaned_FeePool.sol": {
        "*": dict(github="ethereum-optimism/synthetix-optimism", ref="fdd4782ebebd7b4892c8a68000f76708d5d1aa7b",
                  dir="contracts", reason=_SYNTHETIX_FORK)},
    DS + "Iosiro-Synthetix Phase 2 Smart Contract Audit/synthetix-fdd4782ebebd7b4892c8a68000f76708d5d1aa7b/cleaned_Synthetix.sol": {
        "*": dict(github="ethereum-optimism/synthetix-optimism", ref="fdd4782ebebd7b4892c8a68000f76708d5d1aa7b",
                  dir="contracts", reason=_SYNTHETIX_FORK)},
    DS + 'Ackee_Blockchain-Layer_Zero/LayerZero-a5b266aa54714035314cbe5e451b2ec0db81b552/contracts/cleaned_Endpoint.sol': {'*': dict(github='LayerZero-Labs/LayerZero', ref='43ab0aed0fbcd123bcac3d089e74898e25b86c0a', dir='contracts', reason="the snapshot lacks contracts/interfaces (gitignored at the audited commit a5b266aa); LayerZero-Labs/LayerZero commit 43ab0aed, 18 hours later ('missing dependencies for running tests'), adds them; nothing else in the target's imports changes between the two commits")},
    DS + 'Ackee_Blockchain-Layer_Zero/LayerZero-a5b266aa54714035314cbe5e451b2ec0db81b552/contracts/cleaned_Relayer.sol': {'*': dict(github='LayerZero-Labs/LayerZero', ref='43ab0aed0fbcd123bcac3d089e74898e25b86c0a', dir='contracts', reason="the snapshot lacks contracts/interfaces (gitignored at the audited commit a5b266aa); LayerZero-Labs/LayerZero commit 43ab0aed, 18 hours later ('missing dependencies for running tests'), adds them; nothing else in the target's imports changes between the two commits")},
    DS + 'QuillAudits-Pickle Finance-Strategy-Curve-scrv-v4_1/protocol-master/cleaned_strategy-curve-scrv-v4_1.sol': {'*': dict(github='pickle-finance/protocol', ref='6ac44849a45691597dac39e6968c5670b0836924', dir='src/strategies/curve', reason="the snapshot ('protocol-master') holds only this file and names no commit; in pickle-finance/protocol the file is identical to the target (comments and blank lines aside) at commit 6ac44849 (2020-10-23), its last change, so the imports are taken from that commit")},
    DS + 'Hacken-Hyksos/hyksos-contracts-audit/cleaned_HyksosBase.sol': {'*': dict(github='hyksos-fi/hyksos-contracts', ref='df9785b42a4419c0cd85e322c9259231caba09fc', dir='contracts', reason="the snapshot ('hyksos-contracts-audit') lacks DepositQueue.sol and names no commit; in hyksos-fi/hyksos-contracts both audited files (HyksosBase, HyksosCyberkongz) are identical to the targets at commit df9785b4 (2022-05-23)")},
    DS + 'Hacken-Hyksos/hyksos-contracts-audit/cleaned_HyksosCyberkongz.sol': {'*': dict(github='hyksos-fi/hyksos-contracts', ref='df9785b42a4419c0cd85e322c9259231caba09fc', dir='contracts', reason="the snapshot ('hyksos-contracts-audit') lacks DepositQueue.sol and names no commit; in hyksos-fi/hyksos-contracts both audited files (HyksosBase, HyksosCyberkongz) are identical to the targets at commit df9785b4 (2022-05-23)")},
    DS + 'QuillAudits-Dare Smart Contract/code/cleaned_ERC20.sol': {'*': dict(npm='@openzeppelin/contracts', version='4.1.0', dir='token/ERC20', reason="the file is OpenZeppelin's token/ERC20/ERC20.sol of release 4.1.0, identical to it; its imports (IERC20, IERC20Metadata, Context) are taken from that release")},
}


def sources(origin):
    """{import spec: choice} for one corpus file (reasons stripped)."""
    return {spec: {k: v for k, v in choice.items() if k != "reason"}
            for spec, choice in SOURCES.get(origin, {}).items()}


# Files left as they are, with the reason (read by hcg.compiled.report). Keyed by the
# file name in Dataset B.
_WHOLE_FILE = ("every line of the file is labelled ({n} of {n}), import lines included, so any "
               "line that received the imported code would label every imported node; the "
               "imports cannot be supplied without changing the labels")
LEFT_OUT = {
    "dappscan_76be185760_MixinStakingPool.sol": _WHOLE_FILE.format(n=232),
    "dappscan_9e56caf246_AccessToken.sol": _WHOLE_FILE.format(n=191),
    "dappscan_c733c7be99_HackerGold.sol": _WHOLE_FILE.format(n=76),
    "dappscan_ab53634f1c_GNTAllocation.sol": _WHOLE_FILE.format(n=46),
    "dappscan_f053323903_Crowdsale.sol": _WHOLE_FILE.format(n=167),
    "dappscan_c9e66549ba_Escrow.sol": (
        "the file itself uses Notional's build-time macros ($$(ErrorCode(...)), 35 uses), which "
        "their preprocessor expands before solc runs; compiling it would mean rewriting labelled "
        "code lines"),
    "dappscan_247f69aa75_EscrowStorage.sol": (
        "the file itself uses Notional's build-time macros ($$(...), 4 uses), expanded by their "
        "preprocessor before solc runs; compiling it would mean rewriting labelled code lines"),
    "dappscan_70d77802f3_CryptoHeroesUniverse.sol": (
        "the audited code does not compile at its own commit (heroescrypto/cryptoheroes@6cb0eaf8): "
        "setMigrator/migrate use a state variable `migrator` and a type `IMigratorChef` that no "
        "file of the project declares; a fix would add declarations inside the contract"),
    "dappscan_dd286b9ca5_IdleLiquidityModule.sol": (
        "with every import resolved (Uniswap v3 periphery) the unit compiles only with the "
        "optimizer: without it solc 0.7.6 (the pragma's only release) stops with 'Stack too deep' "
        "in generated ABI-decoding code, and upstream's generators compile without the optimizer. "
        "No change to the file can fix this; it is a compile-setting limit"),
    "dappscan_45647c067e_bbi.sol": (
        "imports ./safeMath.sol and ./erc20.sol; the snapshot ('contractBBIT-master') holds only "
        "this file, names no commit, and no repository of that name exists on GitHub"),
    "dappscan_000454ce74_Staking.sol": (
        "imports ./interfaces/IStaking.sol, a project file; the snapshot ('code') names no commit "
        "and no other copy exists in DAppSCAN or in a findable GitHub repository"),
    "dappscan_4609cafa53_main.sol": (
        "imports three project interface files (interfaces/IUniswapV2Router, IUniswapV2Factory, "
        "IUniswapV2Pair); the snapshot ('code') holds only this file and names no repository. "
        "Uniswap's published interfaces exist, but which ones the project copied (Router01/02, "
        "added functions) cannot be told from the source"),
    "dappscan_c91becacd4_Fundum.sol": (
        "all six imports (Address, IBEP20, Context, Ownable, SafeMath, Uniswap) are project files "
        "missing from the snapshot ('code'), which names no repository"),
    "dappscan_62d4b8d977_PMintBurn.sol": (
        "imports project files (assets/TokenBankInterface.sol, erc20/TokenInterface.sol and "
        "others) that the snapshot lacks; the repository (plutos-eth-contract) is not public, and "
        "Plutos' other audited repository in DAppSCAN does not contain these interfaces"),
}
