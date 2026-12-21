# Phase 2 decisions

- Kept the existing checkout and the T4 session named `arat5-phase2` that was running when the unattended instructions arrived. All pushes target `phase2-arat5`.
- Switched from notebook setup to the supplied CLI launcher before training. It uses the repository checkpoint, the same split checks and the unchanged training command. Drive was mounted during setup. The launcher writes to the VM, and the monitor keeps eligible best checkpoints outside Git on the laptop.
- Epoch 5 resumes the epoch 4 weights and learning-rate schedule with reset AdamW moments. Later checkpoints save the optimizer too. We did not rerun the first four epochs.
- Use validation exact F1@5 to choose the checkpoint, decoding rule and combination weight. Report all systems on the same held-out cases. Case examples illustrate scoring and do not determine any settings.
- Keep the separate MARBERTv2 sarcasm study qualitative in the talk. Its scores are outside this project's results files.
- The lock file records the PEFT version installed on the Colab T4. The rest of that file describes the original local environment.
