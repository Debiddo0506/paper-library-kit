# Research Problems & Solutions (Analog / Power Electronics IC Preset)

> Problem IDs here (`### PWR-P01`, etc.) are indexed automatically by `plk search`, `plk gap`, `plk check`, and `paper_hint.py`.

### PWR-P01 High-side dV/dt false turn-on & dead-time shoot-through in MHz GaN drivers (open)
- **Symptom**: Fast switching nodes (> 50 V/ns) inject Miller current across Cgd, causing shoot-through spikes or excessive body-diode conduction loss.
- **Mechanisms**: `dvdt-false-turnon`, `shoot-through-loss`, `reverse-recovery-ringing`
- **Literature comparison**: *(Run `plk search PWR-P01` after ingesting cards)*
- **Status**: open

### PWR-P02 Subharmonic instability and load-transient droop under low-ESR ceramic caps (open)
- **Symptom**: Constant-on-time (COT) or peak current-mode loop enters subharmonic oscillation unless ripple injection compromises transient bandwidth.
- **Mechanisms**: `subharmonic-oscillation`, `load-transient-droop`, `loop-stability-margin`
- **Literature comparison**: *(Run `plk search PWR-P02`)*
- **Status**: open

### PWR-P03 Light-load efficiency drop & bondwire parasitic inductance EMI ringing (open)
- **Symptom**: Switching/quiescent losses dominate below 5% rated load, while power-loop L_loop resonates with Coss to breach CISPR-25 EMI masks.
- **Mechanisms**: `light-load-efficiency`, `zero-voltage-switching`, `common-mode-emi`, `parasitic-inductance`
- **Literature comparison**: *(Run `plk search PWR-P03`)*
- **Status**: open
