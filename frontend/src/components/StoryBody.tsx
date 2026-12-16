import type { SelectResponse, StoryStateResponse } from "../api";
import Inspector from "./Inspector";
import Reader, { type WordSelection } from "./Reader";
import TranslationPractice from "./TranslationPractice";
import styles from "./StoryBody.module.css";

interface StoryBodyProps {
	storyState: StoryStateResponse;
	buttonsDisabled: boolean;
	onRetry: () => void;
	selected: WordSelection | null;
	onSelect: (sentence: number, token: number) => void;
	inspectorResult: SelectResponse | null;
	isLookingUp: boolean;
}

export default function StoryBody({
	storyState,
	buttonsDisabled,
	onRetry,
	selected,
	onSelect,
	inspectorResult,
	isLookingUp,
}: StoryBodyProps) {
	if (storyState.upload_error !== null && storyState.story === null) {
		return (
			<div className="story-upload-error" role="alert">
				<p className="upload-error-text">{storyState.upload_error}</p>
			</div>
		);
	}

	switch (storyState.state) {
		case "generating":
			return (
				<div className="generating">
					<p className="generating-text">Generating story...</p>
				</div>
			);
		case "error":
			return (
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
			);
		case "idle":
		case "ready":
			break;
	}

	const story = storyState.story;
	if (story === null) {
		return <p>No story to show yet. Upload a story or create a new one.</p>;
	}

	return (
		<>
			{storyState.upload_error !== null ? (
				<p className="upload-error" role="alert">
					{storyState.upload_error}
				</p>
			) : null}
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
