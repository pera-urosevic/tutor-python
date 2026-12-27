import { useCallback, useEffect, useRef, useState } from "react";
import { fetchWordsRound, type WordsRoundResponse } from "../api";
import { useSequenceGuard } from "../hooks/useSequenceGuard";
import styles from "./Words.module.css";

const ADVANCE_DELAY_MS = 5000;
const LOAD_ERROR_TEXT = "Could not load a Words round.";

type Feedback = "correct" | "wrong";

export default function Words() {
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
		<main className={`page ${styles["words"]}`}>
			<h1>Words</h1>
			<p className={styles["words-round"]}>Round {roundNumber}</p>
			{round === null && error === null ? <p className="words-loading">Loading...</p> : null}
			{error !== null ? (
				<div className={styles["words-error"]} role="alert">
					<p className={styles["words-error-text"]}>{error}</p>
					<button type="button" className={styles["words-retry"]} onClick={loadRound}>
						Retry
					</button>
				</div>
			) : null}
			{round !== null ? (
				<>
					<p className={styles["words-sentence"]} dir={round.direction}>
						{round.sentence_tokens.map((token, index) => (
							<span key={`${index}-${token}`}>
								{index === round.goal_index ? <span className={solved ? `${styles["words-blank"]} ${styles["words-blank-correct"]}` : styles["words-blank"]}>{solved ? round.answer : ""}</span> : token}
								{index < round.sentence_tokens.length - 1 ? " " : ""}
							</span>
						))}
					</p>
					<div className={styles["words-options"]}>
						{round.options.map((option, index) => {
							const isWrong = wrongIndices.includes(index);
							const isCorrect = solved && option === round.answer;
							return (
								<button key={`${option}-${index}`} type="button" className={[styles["words-option"], isWrong ? styles["words-option-wrong"] : "", isCorrect ? styles["words-option-correct"] : ""].filter(Boolean).join(" ")} disabled={solved || isWrong} onClick={() => handleOptionClick(index)} dir={round.direction}>
									{option}
								</button>
							);
						})}
					</div>
					{feedback === "wrong" ? (
						<p className={`${styles["words-feedback"]} ${styles["words-feedback-wrong"]}`} role="status">
							Not quite. Try again.
						</p>
					) : feedback === "correct" && round !== null ? (
						<p className={`${styles["words-feedback"]} ${styles["words-feedback-correct"]}`} role="status">
							{round.lookup_link !== null ? (
								<a className={styles["words-answer"]} href={round.lookup_link} target="_blank" rel="noopener noreferrer" dir={round.direction}>
									{round.answer}
								</a>
							) : (
								<span className={styles["words-answer"]} dir={round.direction}>
									{round.answer}
								</span>
							)}
							{round.gloss !== null ? (
								<>
									<span className={styles["words-answer-translation"]}>{round.gloss.translation}</span>
									<span className={styles["words-answer-pronunciation"]}>
										{round.gloss.pronunciation || "(no pronunciation)"}
									</span>
								</>
							) : null}
						</p>
					) : null}
				</>
			) : null}
		</main>
	);
}
