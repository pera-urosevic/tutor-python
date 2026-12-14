import { useCallback, useMemo } from "react";
import { deleteStory, fetchStory, regenerateStory, uploadStory } from "./api";
import Inspector from "./components/Inspector";
import Reader from "./components/Reader";
import StoryHeader from "./components/StoryHeader";
import TranslationPractice from "./components/TranslationPractice";
import { useStoryState } from "./hooks/useStoryState";
import { useWordNavigation } from "./hooks/useWordNavigation";
import { useWordSelection } from "./hooks/useWordSelection";

export default function App() {
	const { storyState, pendingCount, buttonsDisabled, isGenerating, runStoryMutation } =
		useStoryState();

	const handleRetry = useCallback(async () => {
		if (pendingCount > 0 || isGenerating) {
			return;
		}
		await runStoryMutation(() => regenerateStory());
	}, [isGenerating, pendingCount, runStoryMutation]);

	const handleNewStory = useCallback(
		(topic: string) => {
			void runStoryMutation(() => regenerateStory(topic));
		},
		[runStoryMutation],
	);

	const handleUploadStory = useCallback(
		(file: File) => {
			void runStoryMutation(() => uploadStory(file));
		},
		[runStoryMutation],
	);

	const handleSelectStory = useCallback(
		(storyId: number) => {
			void runStoryMutation(() => fetchStory(storyId));
		},
		[runStoryMutation],
	);

	const handleRemoveStory = useCallback(
		(storyId: number) => {
			void runStoryMutation(() => deleteStory(storyId));
		},
		[runStoryMutation],
	);

	const sentences = storyState?.story?.sentences ?? [];
	const words = useMemo(
		() =>
			sentences.flatMap((sentence) =>
				sentence.tokens.map((_, token) => ({ sentence: sentence.index, token })),
			),
		[sentences],
	);

	const { selected, inspectorResult, isLookingUp, handleSelect, handleClearSelection } =
		useWordSelection({ sentences, storyState });

	useWordNavigation({
		words,
		selected,
		onSelect: handleSelect,
		onClearSelection: handleClearSelection,
	});

	if (storyState === null) {
		return (
			<main className="page">
				<p>Loading...</p>
			</main>
		);
	}

	return (
		<main className="page">
			<StoryHeader
				storyState={storyState}
				buttonsDisabled={buttonsDisabled}
				onNewStory={handleNewStory}
				onUploadStory={handleUploadStory}
				onSelectStory={handleSelectStory}
				onRemoveStory={handleRemoveStory}
			/>
			<div id="story">
				{storyState.upload_error !== null && storyState.story === null ? (
					<div className="story-upload-error" role="alert">
						<p className="upload-error-text">{storyState.upload_error}</p>
					</div>
				) : storyState.state === "generating" ? (
					<div className="generating">
						<p className="generating-text">Generating story...</p>
					</div>
				) : storyState.state === "error" ? (
					<div className="story-error" role="alert">
						<p className="story-error-text">Could not generate a story.</p>
						<button
							type="button"
							className="story-retry"
							disabled={buttonsDisabled}
							onClick={() => {
								void handleRetry();
							}}
						>
							Try again
						</button>
					</div>
				) : storyState.story !== null ? (
					<>
						{storyState.upload_error !== null ? (
							<p className="upload-error" role="alert">
								{storyState.upload_error}
							</p>
						) : null}
						<h1 className="story-title" dir={storyState.direction}>
							{storyState.story.title}
						</h1>
						<div className="layout">
							<Reader
								sentences={sentences}
								direction={storyState.direction}
								storyId={storyState.selected_story_id}
								selected={selected}
								onSelect={handleSelect}
							/>
							<Inspector result={inspectorResult} loading={isLookingUp} />
						</div>
						<TranslationPractice
							storyId={storyState.selected_story_id}
							disabled={buttonsDisabled}
						/>
					</>
				) : (
					<p>{storyState.state}</p>
				)}
			</div>
		</main>
	);
}
