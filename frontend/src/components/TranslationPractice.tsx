import { useState, type FormEvent } from "react";
import { checkTranslation, errorMessage, type TranslationFeedbackResponse } from "../api";
import { useSequenceGuard } from "../hooks/useSequenceGuard";
import styles from "./TranslationPractice.module.css";

interface TranslationPracticeProps {
	storyId: number | null;
	disabled: boolean;
}

export default function TranslationPractice({ storyId, disabled }: TranslationPracticeProps) {
	const [translation, setTranslation] = useState("");
	const [feedback, setFeedback] = useState<TranslationFeedbackResponse | null>(null);
	const [error, setError] = useState<string | null>(null);
	const [isChecking, setIsChecking] = useState(false);
	const { next: nextSequence, isStale } = useSequenceGuard();

	const [previousStoryId, setPreviousStoryId] = useState(storyId);
	if (previousStoryId !== storyId) {
		setPreviousStoryId(storyId);
		nextSequence();
		setFeedback(null);
		setError(null);
		setIsChecking(false);
	}

	const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
		event.preventDefault();
		const sequence = nextSequence();
		setFeedback(null);
		setError(null);
		setIsChecking(true);
		const request = storyId === null ? { translation } : { translation, story_id: storyId };
		checkTranslation(request)
			.then((result) => {
				if (isStale(sequence)) {
					return;
				}
				setFeedback(result.feedback);
			})
			.catch((error: unknown) => {
				if (isStale(sequence)) {
					return;
				}
				setError(errorMessage(error, "Could not check this translation."));
			})
			.finally(() => {
				// A newer check (or a story change) owns isChecking now. Only the
				// latest sequence may clear it, otherwise a stale response would
				// hide the loading state of the request still in flight.
				if (!isStale(sequence)) {
					setIsChecking(false);
				}
			});
	};

	return (
		<section className={styles["translation-practice"]}>
			<form className={styles["translation-form"]} onSubmit={handleSubmit}>
				<textarea
					id="translation-input"
					className={styles["translation-input"]}
					name="translation"
					rows={6}
					dir="auto"
					placeholder="Type your translation here…"
					value={translation}
					onChange={(event) => {
						setTranslation(event.target.value);
					}}
				/>
				<button type="submit" className={styles["translation-check"]} disabled={disabled || isChecking}>
					Check
				</button>
			</form>
			<div
				id="translation-feedback"
				className={isChecking ? `${styles["translation-feedback"]} ${styles["loading"]}` : styles["translation-feedback"]}
				aria-live="polite"
			>
				{error !== null ? (
					<p className={styles["translation-error"]} role="alert">
						{error}
					</p>
				) : feedback !== null ? (
					<>
						<h2 className={styles["translation-verdict"]} dir="auto">
							{feedback.verdict}
						</h2>
						{feedback.corrections.length > 0 ? (
							<>
								<h2 className={styles["translation-heading"]}>Corrections</h2>
								<ul className={styles["translation-corrections"]}>
									{feedback.corrections.map((correction) => (
										<li
											className={styles["translation-correction"]}
											key={`${correction.original}::${correction.corrected}::${correction.explanation}`}
										>
											<p className={styles["correction-text"]} dir="auto">
												<span className={styles["correction-original"]}>{correction.original}</span> →{" "}
												<span className={styles["correction-corrected"]}>{correction.corrected}</span>
											</p>
											<p className={styles["correction-explanation"]} dir="auto">
												{correction.explanation}
											</p>
										</li>
									))}
								</ul>
							</>
						) : null}
					</>
				) : null}
			</div>
		</section>
	);
}
