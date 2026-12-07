"""Estimate annual value from caller-supplied assumptions."""
from argparse import ArgumentParser


def estimate(volume, defect_rate, incremental_detection, escaped_defect_cost,
             false_reject_rate, false_reject_cost, hardware_cost, annual_opex):
    acceptable = volume * (1 - defect_rate)
    avoided = volume * defect_rate * incremental_detection * escaped_defect_cost
    false_rejects = acceptable * false_reject_rate * false_reject_cost
    annual_net = avoided - false_rejects - annual_opex
    return annual_net, annual_net - hardware_cost, hardware_cost / annual_net if annual_net > 0 else None


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    for arg in ('volume', 'defect-rate', 'incremental-detection', 'escaped-defect-cost',
                'false-reject-rate', 'false-reject-cost', 'hardware-cost', 'annual-opex'):
        parser.add_argument('--' + arg, type=float, required=True)
    values = vars(parser.parse_args())
    if any(not 0 <= values[k] <= 1 for k in ('defect_rate', 'incremental_detection', 'false_reject_rate')):
        parser.error('Rates and incremental detection must be fractions between 0 and 1.')
    if any(value < 0 for value in values.values()):
        parser.error('Inputs must be nonnegative.')
    net, year_one, years = estimate(**values)
    print(f'Estimated annual operating benefit: {net:,.2f}')
    print(f'Estimated first-year benefit after hardware: {year_one:,.2f}')
    print('Estimated payback: ' + (f'{years:.2f} years' if years is not None else 'no positive annual benefit'))
