PYTHON ?= python3
ANIMATION_INPUT ?=
ANIMATION_OUTPUT ?=
VIDEO_ENV ?= $(HOME)/.conda/envs/qcos-video
VIDEO_REQUEST ?= examples/lesson_requests/feynman-faraday-induction.json
VIDEO_TOPIC ?=
VIDEO_RENDER ?=
VIDEO_RIGHTS_CONFIRMED ?=

.PHONY: all cli lib id verify clean test test-c17 test-mir test-media test-animation demo-video projectile-preview setup-video video topic-video topic-video-render

all: ; $(PYTHON) tools/build.py all
cli: ; $(PYTHON) tools/build.py cli
lib: ; $(PYTHON) tools/build.py lib
id: ; $(PYTHON) tools/build.py id
verify: ; $(PYTHON) tools/build.py verify
clean: ; $(PYTHON) tools/build.py clean

test: cli test-c17 test-mir
	$(PYTHON) tools/build.py verify
	./build/saem_cli --source-id
	echo '{"id":1,"method":"gen.topics","args":{}}' | ./build/saem_cli
	echo '{"id":2,"method":"qcos.boot","args":{}}' | ./build/saem_cli

test-c17:
	mkdir -p build
	$(CC) -std=c17 -Wall -Wextra -Werror -pedantic \
		-Icore/c17 core/c17/scene.c tests/c17/test_scene.c \
		-o build/qcos_scene_test
	./build/qcos_scene_test

test-mir:
	mkdir -p build
	$(CC) -std=c17 -Wall -Wextra -Werror -pedantic \
		-Icore/c17 core/c17/machine_ir.c tests/c17/test_machine_ir.c \
		-o build/qcos_machine_ir_test
	./build/qcos_machine_ir_test
	$(PYTHON) -m unittest discover -s tests -p 'test_machine_ir.py'

test-media:
	mkdir -p build
	$(CC) -std=c17 -Wall -Wextra -Werror -pedantic \
		-Icore/c17 core/c17/scene.c core/c17/media_demo.c \
		-o build/qcos_media_demo
	QCOS_MEDIA_DEMO=./build/qcos_media_demo \
		$(PYTHON) tests/test_c17_media.py

test-animation:
	cargo test --manifest-path graphics/rust/Cargo.toml

demo-video:
	mkdir -p build
	$(CC) -std=c17 -Wall -Wextra -Werror -pedantic \
		-Icore/c17 core/c17/scene.c core/c17/media_demo.c \
		-o build/qcos_media_demo
	./build/qcos_media_demo build/qcos-demo.avi

projectile-preview:
	$(PYTHON) tools/projectile_video.py \
		$(if $(ANIMATION_INPUT),--input "$(ANIMATION_INPUT)",) \
		$(if $(ANIMATION_OUTPUT),--output "$(ANIMATION_OUTPUT)",)

setup-video:
	QCOS_VIDEO_ENV="$(VIDEO_ENV)" bash tools/setup_video_env.sh

video:
	conda run --prefix "$(VIDEO_ENV)" python tools/lesson_pipeline.py "$(VIDEO_REQUEST)" --render $(if $(VIDEO_RIGHTS_CONFIRMED),--rights-confirmed,)

topic-video:
	@test -n "$(VIDEO_TOPIC)" || { echo "Set VIDEO_TOPIC to a curated topic." >&2; exit 2; }
	$(PYTHON) tools/topic_to_video.py "$(VIDEO_TOPIC)" $(if $(filter 1 true,$(VIDEO_RENDER)),--render,)

topic-video-render:
	@test -n "$(VIDEO_TOPIC)" || { echo "Set VIDEO_TOPIC to a curated topic." >&2; exit 2; }
	conda run --prefix "$(VIDEO_ENV)" python tools/topic_to_video.py \
		"$(VIDEO_TOPIC)" --render
