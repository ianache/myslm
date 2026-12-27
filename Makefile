.PHONY: build test acceptance
build:
	cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
	cmake --build build --config Release -j 2
test:
	python3 -m unittest discover -s tests -v
acceptance:
	python3 scripts/acceptance.py --model "$(MODEL)"
