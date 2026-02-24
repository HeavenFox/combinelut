# CombineLuts

A CLI tool to combine and invert `.cube` LUT files into a single output LUT using [colour-science](https://www.colour-science.org/).

## Installation

```bash
uv sync
```

## Usage

```bash
uv run python main.py <lut_files...> [options]
```

Place `-1` after a LUT file to invert it.

### Options

| Flag             | Description                          | Default        |
| ---------------- | ------------------------------------ | -------------- |
| `--output`, `-o` | Output `.cube` file path             | `result.cube`  |
| `--size`, `-s`   | Output LUT grid size                 | `65`           |

### Examples

Combine three LUTs (inverting the second one):

```bash
uv run python main.py lut1.cube lut2.cube -1 lut3.cube --output result.cube --size 65
```

Apply a LUT then undo it (produces an identity LUT):

```bash
uv run python main.py lut.cube lut.cube -1 --output identity.cube
```
