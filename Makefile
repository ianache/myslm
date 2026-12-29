.PHONY: build test acceptance
build:
	cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
	cmake --build build --config Release -j 2
test:
	python3 -m unittest discover -s tests -v
acceptance:
	python3 scripts/acceptance.py --model "$(MODEL)"

.PHONY: api-build api-test api-score api-evaluate api-acceptance
api-build:
	cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
	cmake --build build --config Release --target system-one-api system-one-unit -j 2
api-test:
	ctest --test-dir build --output-on-failure
	python3 -m unittest discover -s tests -p "test_system_one*.py" -v
api-score:
	python3 scripts/api_score_dataset.py --dataset "$(DATASET)" --model "$(MODEL)" --engine "$(ENGINE)" --output "$(SCORED)"
api-evaluate:
	python3 scripts/api_calibrate.py --scored "$(SCORED)" --output "$(PROFILE)" --decision "$(DECISION)" --engine "$(ENGINE)"
api-acceptance:
	python3 scripts/api_acceptance.py --model "$(MODEL)"
