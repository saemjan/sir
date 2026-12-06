use qcos_graphic::machine_ir::{Instruction, Opcode, Program, WIRE_MAX_SIZE};
use std::io::{self, Write};

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let mut program = Program::new();
    for instruction in [
        Instruction::new(Opcode::ConstI32, 0, 0, 0, 40),
        Instruction::new(Opcode::ConstI32, 1, 0, 0, 2),
        Instruction::new(Opcode::AddI32, 2, 0, 1, 0),
        Instruction::new(Opcode::ReturnI32, 0, 2, 0, 0),
    ] {
        program.push(instruction)?;
    }

    let mut wire = [0u8; WIRE_MAX_SIZE];
    let written = program.encode(&mut wire)?;
    io::stdout().write_all(&wire[..written])?;
    Ok(())
}
