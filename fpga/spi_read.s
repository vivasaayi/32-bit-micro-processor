# SPI flash bring-up: drive the SoC's SPI master to read a serial NOR flash.
#   1. JEDEC ID  (cmd 0x9F): read 3 ID bytes -> expect EF 40 18
#   2. READ DATA (cmd 0x03 + 24-bit addr 0): read 4 bytes from flash offset 0
# All 7 bytes are echoed on the UART so the testbench can check them against the
# preloaded flash image. Halts (ebreak) when done.
#
#   UART 0x10000000 : +0 TX (store byte; load {..,busy})
#   SPI  0x10003000 : +0 CTRL/STATUS (write bit0=CS assert; read bit0=busy)
#                     +4 DATA        (write byte -> 8-bit xfer; read -> rx byte)

    .equ UART, 0x10000000
    .equ SPI,  0x10003000

.section .text
.globl _start
_start:
    li   s0, UART
    li   s1, SPI

    # ---- JEDEC ID: 0x9F, then 3 dummy bytes clock the ID out ----
    li   a0, 1
    sw   a0, 0(s1)            # CS assert
    li   a0, 0x9F
    call spi_xfer            # send command (rx ignored)
    li   a0, 0
    call spi_xfer
    call uart_putc           # ID byte 0
    li   a0, 0
    call spi_xfer
    call uart_putc           # ID byte 1
    li   a0, 0
    call spi_xfer
    call uart_putc           # ID byte 2
    sw   zero, 0(s1)         # CS deassert

    # ---- READ DATA from address 0x000000: 0x03 + 3 addr bytes, then stream ----
    li   a0, 1
    sw   a0, 0(s1)           # CS assert
    li   a0, 0x03
    call spi_xfer            # READ command
    li   a0, 0
    call spi_xfer            # addr[23:16]
    li   a0, 0
    call spi_xfer            # addr[15:8]
    li   a0, 0
    call spi_xfer            # addr[7:0]
    li   s2, 4               # read 4 data bytes
read_loop:
    li   a0, 0
    call spi_xfer           # dummy out, data in
    call uart_putc
    addi s2, s2, -1
    bnez s2, read_loop
    sw   zero, 0(s1)         # CS deassert

    ebreak

# spi_xfer(a0 = byte out) -> a0 = byte in
spi_xfer:
    sw   a0, 4(s1)           # start an 8-bit transfer
1:  lw   t0, 0(s1)           # poll busy (STATUS bit0)
    andi t0, t0, 1
    bnez t0, 1b
    lw   a0, 4(s1)           # received byte
    ret

# uart_putc(a0 = byte)
uart_putc:
1:  lw   t0, 0(s0)           # wait until TX not busy
    andi t0, t0, 1
    bnez t0, 1b
    sb   a0, 0(s0)
    ret
