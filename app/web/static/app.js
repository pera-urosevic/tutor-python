const SELECTED_CLASS = "selected";

function wordElements() {
	return Array.from(document.querySelectorAll(".reader .word"));
}

function selectedIndex(words) {
	return words.findIndex((word) => word.classList.contains(SELECTED_CLASS));
}

function clearSelection(words) {
	for (const word of words) {
		word.classList.remove(SELECTED_CLASS);
	}
}

function playPronunciation(text) {
	const player = document.getElementById("pronunciation");
	if (!player || !text) {
		return;
	}
	player.src = `/audio?text=${encodeURIComponent(text)}`;
	player.play().catch(() => {});
}

function sentenceText(word) {
	const sentence = word.closest(".sentence");
	return sentence ? sentence.textContent : "";
}

function showIdle() {
	const inspector = document.getElementById("inspector");
	if (!inspector) {
		return;
	}
	const idle = document.createElement("p");
	idle.className = "inspector-idle";
	idle.textContent = inspector.dataset.idleText || "Select a word";
	inspector.replaceChildren(idle);
}

function postSelection(word) {
	if (typeof htmx === "undefined") {
		return;
	}
	htmx.ajax("POST", "/select", {
		target: "#inspector",
		swap: "outerHTML",
		values: {
			sentence: word.dataset.sentence,
			token: word.dataset.token,
		},
	});
}

function selectWord(words, word) {
	clearSelection(words);
	postSelection(word);
}

document.addEventListener("click", (event) => {
	const target = event.target;
	if (!(target instanceof Element)) {
		return;
	}
	const word = target.closest(".reader .word");
	if (word) {
		clearSelection(wordElements());
	}
});

document.addEventListener("keydown", (event) => {
	const words = wordElements();
	if (words.length === 0) {
		return;
	}
	const index = selectedIndex(words);
	if (event.key === "ArrowRight" || event.key === "n") {
		event.preventDefault();
		selectWord(words, words[Math.min(index + 1, words.length - 1)] ?? words[0]);
	} else if (event.key === "ArrowLeft" || event.key === "p") {
		event.preventDefault();
		selectWord(words, index <= 0 ? words[words.length - 1] : words[index - 1]);
	} else if (event.key === "Enter" && !event.repeat) {
		const word = words[index];
		if (word) {
			event.preventDefault();
			playPronunciation(word.textContent);
		}
	} else if (event.key === "s" && !event.repeat) {
		const word = words[index];
		if (word) {
			event.preventDefault();
			playPronunciation(sentenceText(word));
		}
	} else if (event.key === "Escape") {
		event.preventDefault();
		clearSelection(words);
		showIdle();
	}
});
