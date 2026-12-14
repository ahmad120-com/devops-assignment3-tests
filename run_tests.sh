#!/bin/sh
# Runs all Selenium tests and writes the results into /results
mkdir -p /results
pytest --junitxml=/results/results.xml --html=/results/report.html --self-contained-html \
  > /results/pytest-output.txt 2>&1
rc=$?
cat /results/pytest-output.txt
exit $rc
