from decimal import Decimal


def conic_gradient(slices):
    positive_slices = [
        (Decimal(amount), color)
        for amount, color in slices
        if amount > 0
    ]
    total = sum((amount for amount, _ in positive_slices), Decimal("0"))
    if not total:
        return "#e7ebf1 0% 100%"

    stops = []
    position = Decimal("0")
    for index, (amount, color) in enumerate(positive_slices):
        next_position = (
            Decimal("100")
            if index == len(positive_slices) - 1
            else position + amount / total * Decimal("100")
        )
        stops.append(f"{color} {position:.2f}% {next_position:.2f}%")
        position = next_position
    return ", ".join(stops)
