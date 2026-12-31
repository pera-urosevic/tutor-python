import { useState } from "react";
import {
	deleteStory,
	errorMessage,
	fetchStory,
	regenerateStory,
	uploadStory,
	type SentenceResponse,
} from "./api";
import HomeFab from "./components/HomeFab";
import LandingPage from "./components/LandingPage";
import Profiles from "./components/Profiles";
import StoryBody from "./components/StoryBody";
import StoryHeader from "./components/StoryHeader";
import Words from "./components/Words";
import { useStoryState } from "./hooks/useStoryState";
import { useWordNavigation } from "./hooks/useWordNavigation";
import { useWordSelection } from "./hooks/useWordSelection";

const EMPTY_SENTENCES: SentenceResponse[] = [];

function StoriesView() {
	const { storyState, pendingCount, buttonsDisabled, isGenerating, runStoryMutation } =
		useStoryState();
	const [uploadError, setUploadError] = useState<string | null>(null);

	const handleRetry = async () => {
		if (pendingCount > 0 || isGenerating) {
			return;
		}
		setUploadError(null);
		try {
			await runStoryMutation(() => regenerateStory());
		} catch {
			// Keep the current state so the action can be tried again.
		}
	};

	const handleNewStory = (topic: string) => {
		setUploadError(null);
		void runStoryMutation(() => regenerateStory(topic)).catch(() => {});
	};

	const handleUploadStory = (file: File) => {
		setUploadError(null);
		void runStoryMutation(() => uploadStory(file)).catch((error: unknown) => {
			setUploadError(errorMessage(error, "Could not upload that file."));
		});
	};

	const handleSelectStory = (storyId: number) => {
		setUploadError(null);
		void runStoryMutation(() => fetchStory(storyId)).catch(() => {});
	};

	const handleRemoveStory = (storyId: number) => {
		setUploadError(null);
		void runStoryMutation(() => deleteStory(storyId)).catch(() => {});
	};

	const sentences = storyState?.story?.sentences ?? EMPTY_SENTENCES;
	const words = sentences.flatMap((sentence) =>
		sentence.tokens.map((_, token) => ({ sentence: sentence.index, token })),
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

	const targetLang = storyState.story?.target_lang ?? storyState.target_lang;
	const nativeLang = storyState.story?.native_lang ?? storyState.native_lang;

	return (
		<main className="page">
			<StoryHeader
				targetLang={targetLang}
				nativeLang={nativeLang}
				stories={storyState.stories}
				selectedStoryId={storyState.selected_story_id}
				buttonsDisabled={buttonsDisabled}
				onNewStory={handleNewStory}
				onUploadStory={handleUploadStory}
				onSelectStory={handleSelectStory}
				onRemoveStory={handleRemoveStory}
			/>
			<div id="story">
				<StoryBody
					storyState={storyState}
					uploadError={uploadError}
					buttonsDisabled={buttonsDisabled}
					onRetry={handleRetry}
					selected={selected}
					onSelect={handleSelect}
					inspectorResult={inspectorResult}
					isLookingUp={isLookingUp}
				/>
			</div>
		</main>
	);
}

export default function App() {
	const [view, setView] = useState<"landing" | "stories" | "words" | "profiles">("landing");

	if (view === "landing") {
		return (
			<LandingPage
				onOpenStories={() => setView("stories")}
				onOpenWords={() => setView("words")}
				onOpenProfiles={() => setView("profiles")}
			/>
		);
	}

	return (
		<>
			{view === "words" && <Words />}
			{view === "profiles" && <Profiles />}
			{view === "stories" && <StoriesView />}
			<HomeFab onClick={() => setView("landing")} />
		</>
	);
}
