import argparse
from html import parser
import json
import sys
from functools import partial
from pathlib import Path

from colorama import Fore, Style

from pathschema import validate
from pathschema.exceptions import SchemaError
from pathschema.models import ValidationResult


def parse_arguments():
	parser = argparse.ArgumentParser(description="Validate a directory against a schema")
	parser.add_argument('schema', type=Path, help='Path to schema file')
	parser.add_argument('directory', type=Path, help='Path to directory to validate')
	parser.add_argument('-e', '--errors-only', action='store_true', default=False, help='Only show errors')
	parser.add_argument('-q', '--quiet', action='count', default=0, help='Do not print results. If repeated, do not print schema errors either.')
	group = parser.add_argument_group('format options')
	group.add_argument('-j', '--json', action='count', default=False, help='Print results as JSON. If repeated, pretty-print results as JSON.')
	group.add_argument('-p', '--posix-paths', action='store_true', default=False, help='Format printed result paths as POSIX')
	return parser.parse_args()


printerr = partial(print, file=sys.stderr)


def main():
	args = parse_arguments()

	schema = ''
	with open(args.schema, 'r') as f:
		schema = f.read()

	result = None
	try:
		result = validate(args.directory, schema)
	except SchemaError as e:
		if args.quiet < 2:
			printerr('Error in schema definition')
			printerr(str(e))
		exit(-1)

	if args.quiet < 1:
		kwargs = {
			'errors_only': args.errors_only,
			'as_posix': args.posix_paths,
		}
		if args.json:
			print_results_json(result, **kwargs, pretty=(args.json > 1))
		else:
			print_results(result, **kwargs)

	num_errors = sum(len(errors) for errors in result.errors_by_path.values())
	exit(num_errors)


def print_results_json(results: ValidationResult, errors_only=False, as_posix=False, pretty=False):
	"""Prints the validation results to the console as JSON"""
	format_path = Path.as_posix if as_posix else str
	data = {format_path(path): errors for (path, errors) in results.errors_by_path.items() if not errors_only or errors}
	kwargs = {'indent': '\t', 'sort_keys': True} if pretty else {}
	print(json.dumps(data, **kwargs))


def print_results(results: ValidationResult, errors_only=False, as_posix=False):
	"""Prints the validation results to the console in a human readable way"""
	format_path = Path.as_posix if as_posix else str

	print()

	num_of_errors = 0
	num_of_path = 0

	for path, errors in results.errors_by_path.items():
		num_of_path += 1
		if(len(errors) > 0 ):
			num_of_errors += 1
			print(f'{Fore.RED}FAIL  ', end='')
		else:
			if errors_only : continue
			print('  OK  ', end='')

		print(f'{format_path(path)}{Style.RESET_ALL}')

		for error in errors:
			print(f'{Fore.RED}\t{error}{Style.RESET_ALL}')

	# spacing
	print()

	score = f'{num_of_path-num_of_errors}/{num_of_path}'

	print(f'Valid paths: {score}')

	if(num_of_errors > 0):
		print(f'{Fore.RED}{Style.BRIGHT}FAILED{Style.RESET_ALL}')
	else:
		print(f'{Fore.GREEN}{Style.BRIGHT}PASSED{Style.RESET_ALL}')



if __name__ == '__main__':
	main()
