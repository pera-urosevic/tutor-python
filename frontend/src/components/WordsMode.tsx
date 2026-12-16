import { useCallback, useEffect, useRef, useState } from "react";
import { fetchWordsRound, type WordsRoundResponse } from "../api";
import { useSequenceGuard } from "../hooks/useSequenceGuard";
import "./WordsMode.css";

const ADVANCE_DELAY_MS = 1000;
const LOAD_ERROR_TEXT = "Could not load a Words round.";

type Feedback = "correct" | "wrong";

export default function WordsMode() {
	const [roundNumber, setRoundNumber] = useState(1);
	const [round, setRound] = useState<WordsRoundResponse | null>(null);
	const [error, setError] = useState<string | null>(null);
	const [solved, setSolved] = useState(false);
	const [wrongIndices, setWrongIndices] = useState<number[]>([]);
	const [feedback, setFeedback] = useState<Feedback | null>(null);
	const { next: nextSequence, isStale } = useSequenceGuard();
	const advanceTimerRef = useRef<number | null>(null);

	const requestRound = useCallback(() => {
		const sequence = nextSequence();
		fetchWordsRound()
			.then((data) => {
				if (isStale(sequence)) {
					return;
				}
				setRound(data);
			})
			.catch(() => {
				if (isStale(sequence)) {
					return;
				}
				setError(LOAD_ERROR_TEXT);
			});
	}, [isStale, nextSequence]);

	const loadRound = useCallback(() => {
		if (advanceTimerRef.current !== null) {
			window.clearTimeout(advanceTimerRef.current);
			advanceTimerRef.current = null;
		}
		setRound(null);
		setError(null);
		setSolved(false);
		setWrongIndices([]);
		setFeedback(null);
		requestRound();
	}, [requestRound]);

	useEffect(() => {
		requestRound();
		return () => {
			nextSequence();
			if (advanceTimerRef.current !== null) {
				window.clearTimeout(advanceTimerRef.current);
				advanceTimerRef.current = null;
			}
		};
	}, [requestRound, nextSequence]);

	const advanceRound = useCallback(() => {
		setRoundNumber((number) => number + 1);
		loadRound();
	}, [loadRound]);

	const handleOptionClick = (index: number) => {
		if (round === null || solved || wrongIndices.includes(index)) {
			return;
		}
		if (round.options[index] === round.answer) {
			setSolved(true);
			setFeedback("correct");
			advanceTimerRef.current = window.setTimeout(() => {
				advanceTimerRef.current = null;
				advanceRound();
			}, ADVANCE_DELAY_MS);
			return;
		}
		setWrongIndices((indices) => [...indices, index]);
		setFeedback("wrong");
	};

	return (
		<main className="page words-mode">
			<h1>Words</h1>
			<p className="words-round">Round {roundNumber}</p>
			{round === null && error === null ? <p className="words-loading">Loading...</p> : null}
			{error !== null ? (
				<div className="words-error" role="alert">
					<p className="words-error-text">{error}</p>
					<button type="button" className="words-retry" onClick={loadRound}>
						Retry
					</button>
				</div>
			) : null}
			{round !== null ? (
				<>
					<p className="words-sentence" dir={round.direction}>
						{round.sentence_tokens.map((token, index) => (
							<span key={`${index}-${token}`}>
								{index === round.goal_index ? <span className={solved ? "words-blank words-blank-correct" : "words-blank"}>{solved ? round.answer : ""}</span> : token}
								{index < round.sentence_tokens.length - 1 ? " " : ""}
							</span>
						))}
					</p>
					<div className="words-options">
						{round.options.map((option, index) => {
							const isWrong = wrongIndices.includes(index);
							const isCorrect = solved && option === round.answer;
							return (
								<button key={`${option}-${index}`} type="button" className={["words-option", isWrong ? "words-option-wrong" : "", isCorrect ? "words-option-correct" : ""].filter(Boolean).join(" ")} disabled={solved || isWrong} onClick={() => handleOptionClick(index)} dir={round.direction}>
									{option}
								</button>
							);
						})}
					</div>
					{feedback !== null ? (
						<p className={feedback === "correct" ? "words-feedback words-feedback-correct" : "words-feedback words-feedback-wrong"} role="status">
							{feedback === "correct" ? "Correct!" : "Not quite. Try again."}
						</p>
					) : null}
				</>
			) : null}
		</main>
	);
}
