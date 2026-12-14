"""A static, standalone SVG for the paper and GitHub README."""

from design import ORDERS, POSITIONS, SIZES


def plot(cells):
    values = {(c["size"], c["position"], c["question"]): c["accuracy"] for c in cells}
    colors = ("#2664b9", "#b54d1c")
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="940" height="408" viewBox="0 0 940 408" role="img" aria-labelledby="title desc">',
        '<title id="title">Exact-match accuracy by target position</title>',
        '<desc id="desc">Paired horizontal bars compare a question before and after the table. Each bar is labeled with its percentage.</desc>',
        '<rect width="940" height="408" rx="14" fill="#f6f7f9"/>',
        '<g font-family="Arial, Helvetica, sans-serif" fill="#172b40">',
        '<text x="30" y="42" font-size="23" font-weight="bold">Can the model find the right letter?</text>',
        f'<text x="31" y="69" font-size="15" fill="#465b70">Exact match · n = {cells[0]["n"]} per condition</text>',
    ]
    for j, color in enumerate(colors):
        x = 552 + j * 184
        svg.append(f'<rect x="{x}" y="36" width="15" height="15" rx="3" fill="{color}"/>')
        svg.append(f'<text x="{x+23}" y="49" font-size="15">Question {ORDERS[j]}</text>')
    for panel, size in enumerate(SIZES):
        left = 20 + panel * 458
        start = left + 88
        svg.extend([
            f'<rect x="{left}" y="91" width="442" height="297" rx="10" fill="white"/>',
            f'<text x="{left+16}" y="122" font-size="18" font-weight="bold">{size} rows</text>',
        ])
        for tick in (0, 25, 50, 75, 100):
            x = start + 2.8 * tick
            svg.append(f'<path d="M{x:g} 143 V348" stroke="#dce3eb"/>')
            svg.append(f'<text x="{x:g}" y="369" text-anchor="middle" font-size="13" fill="#53677a">{tick}%</text>')
        for i, position in enumerate(POSITIONS):
            y = 151 + i * 71
            svg.append(f'<text x="{left+16}" y="{y+27}" font-size="15">{position.title()}</text>')
            for j, order in enumerate(ORDERS):
                acc = values[size, position, order]
                width = 280 * acc
                top = y + j * 24
                svg.append(f'<rect x="{start}" y="{top}" width="{width:.2f}" height="19" rx="3" fill="{colors[j]}"/>')
                svg.append(f'<text x="{start+width+6:.2f}" y="{top+15}" font-size="14" font-weight="bold">{acc:.1%}</text>')
    return "\n".join([*svg, "</g>", "</svg>", ""])
