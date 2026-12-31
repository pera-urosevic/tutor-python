import type { SelectResponse, StoryStateResponse } from "../api";
import Inspector from "./Inspector";
import Reader, { type WordSelection } from "./Reader";
import TranslationPractice from "./TranslationPractice";
import styles from "./StoryBody.module.css";

interface StoryBodyProps {
	storyState: StoryStateResponse;
	uploadError: string | null;
	buttonsDisabled: boolean;
	onRetry: () => void;
	selected: WordSelection | null;
	onSelect: (sentence: number, token: number) => void;
	inspectorResult: SelectResponse | null;
	isLookingUp: boolean;
}

export default function StoryBody({
	storyState,
	uploadError,
	buttonsDisabled,
	onRetry,
	selected,
	onSelect,
	inspectorResult,
	isLookingUp,
}: StoryBodyProps) {
	const uploadErrorAlert =
		uploadError !== null ? (
			<p className="upload-error" role="alert">
				{uploadError}
			</p>
		) : null;

	switch (storyState.state) {
		case "generating":
			return (
				<>
					{uploadErrorAlert}
					<div className="generating">
						<p className="generating-text">Generating story...</p>
					</div>
				</>
			);
		case "error":
			return (
				<>
					{uploadErrorAlert}
					<div className="story-error" role="alert">
						<p className="story-error-text">Could not generate a story.</p>
						<button
							type="button"
							className={styles["story-retry"]}
							disabled={buttonsDisabled}
							onClick={() => {
								void onRetry();
							}}
						>
							Try again
						</button>
					</div>
				</>
			);
		case "idle":
		case "ready":
			break;
	}

	const story = storyState.story;
	if (story === null) {
		return (
			<>
				{uploadErrorAlert}
				<p>
					No story to show yet. Press <strong>New story</strong> or upload a story.
				</p>
			</>
		);
	}

	return (
		<>
			{uploadErrorAlert}
			<h1 className={styles["story-title"]} dir={storyState.direction}>
				{story.title}
			</h1>
			<div className={styles["layout"]}>
				<Reader
					sentences={story.sentences}
					direction={storyState.direction}
					storyId={storyState.selected_story_id}
					selected={selected}
					onSelect={onSelect}
				/>
				<Inspector result={inspectorResult} loading={isLookingUp} />
			</div>
			<TranslationPractice storyId={storyState.selected_story_id} disabled={buttonsDisabled} />
		</>
	);
}
