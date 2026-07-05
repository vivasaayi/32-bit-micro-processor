# Legacy modules (not part of the AruviX SoC)

Earlier-generation peripherals kept for history. They are NOT instantiated by
the synthesizable SoC (`fpga/aruvix_soc.v`) — its authoritative parts list is
the RTL list in `fpga/Makefile`. Superseded by: `uart_tx.v`/`uart_rx.v`,
`mtimer.v`, the core's built-in trap logic, and `text_vram.v`.
