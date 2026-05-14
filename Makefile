.PHONY: install session1 session2 demo clean

install:
	pip install -r requirements.txt

session1:
	python run.py 1

session2:
	python run.py 2

demo:
	python run.py

clean:
	rm -f memory.json transcripts/*.log

lint:
	python -m py_compile agent.py
	python -m py_compile memory.py
	python -m py_compile run.py
	@echo "All files compile cleanly."
