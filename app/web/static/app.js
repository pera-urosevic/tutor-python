const SELECTED_CLASS = "selected";

function wordElements() {
	return Array.from(document.querySelectorAll(".reader .word"));
}

function isTextEntry(target) {
	return (
		target instanceof HTMLElement &&
		(target.isContentEditable ||
			target.tagName === "INPUT" ||
			target.tagName === "TEXTAREA" ||
			target.tagName === "SELECT")
	);
}

function selectedIndex(words) {
	return words.findIndex((word) => word.classList.contains(SELECTED_CLASS));
}

function clearSelection(words) {
	for (const word of words) {
		word.classList.remove(SELECTED_CLASS);
	}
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
	const values = {
		sentence: word.dataset.sentence,
		token: word.dataset.token,
	};
	if (word.dataset.story) {
		values.story_id = word.dataset.story;
	}
	htmx.ajax("POST", "/select", {
		target: "#inspector",
		swap: "outerHTML",
		values,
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

document.addEventListener("submit", (event) => {
	const target = event.target;
	if (!(target instanceof Element) || !target.closest(".translation-form")) {
		return;
	}
	const feedback = document.getElementById("translation-feedback");
	if (feedback) {
		feedback.replaceChildren();
	}
});

document.addEventListener("keydown", (event) => {
	if (isTextEntry(event.target)) {
		return;
	}
	const words = wordElements();
	if (words.length === 0) {
		return;
	}
	const index = selectedIndex(words);
	if (event.key === "ArrowRight" || event.key === "n") {
		event.preventDefault();
		selectWord(words, words[(index + 1) % words.length]);
	} else if (event.key === "ArrowLeft" || event.key === "p") {
		event.preventDefault();
		selectWord(words, index <= 0 ? words[words.length - 1] : words[index - 1]);
	} else if (event.key === "Escape") {
		event.preventDefault();
		clearSelection(words);
		showIdle();
	}
});
