# Selenium tests - CSC418 Assignment 3 (Test repo)

Muhammad Ahmad (FA23-BDS-048)

20 automated Selenium test cases (Python + pytest) for the Student Records web app
(https://github.com/ahmad120-com/devops-assignment3-app). Chrome runs in **headless** mode.

Run with Docker (this is what Jenkins does):

```
docker build -t a3-selenium-tests .
docker run --rm --network host --shm-size=1g -e BASE_URL=http://localhost -v "$PWD/results:/results" a3-selenium-tests
```

Results: `results/results.xml` (JUnit), `results/report.html`, `results/pytest-output.txt`.
