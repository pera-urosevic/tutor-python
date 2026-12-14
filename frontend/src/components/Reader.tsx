import { Fragment } from "react";
import type { SentenceResponse } from "../api";

export interface WordSelection {
	sentence: number;
	token: number;
}

interface ReaderProps {
	sentences: SentenceResponse[];
	direction: string;
	storyId: number | null;
	selected: WordSelection | null;
	onSelect: (sentence: number, token: number) => void;
}

export default function Reader({ sentences, direction, storyId, selected, onSelect }: ReaderProps) {
	return (
		<article className="reader" dir={direction}>
			{sentences.map((sentence) => (
				<p className="sentence" key={sentence.index}>
					{sentence.tokens.map((token, tokenIndex) => {
						const isSelected =
							selected !== null &&
							selected.sentence === sentence.index &&
							selected.token === tokenIndex;

						return (
							<Fragment key={tokenIndex}>
								{tokenIndex > 0 ? " " : null}
								<span
									className={isSelected ? "word selected" : "word"}
									id={`word-${sentence.index}-${tokenIndex}`}
									role="button"
									tabIndex={0}
									aria-pressed={isSelected}
									data-sentence={sentence.index}
									data-token={tokenIndex}
									{...(storyId !== null ? { "data-story": storyId } : {})}
									onClick={() => {
										onSelect(sentence.index, tokenIndex);
									}}
									onKeyDown={(event) => {
										if (event.key === "Enter" || event.key === " ") {
											if (event.key === " ") {
												event.preventDefault();
											}
											onSelect(sentence.index, tokenIndex);
										}
									}}
								>
									{token}
								</span>
							</Fragment>
						);
					})}
				</p>
			))}
		</article>
	);
}
