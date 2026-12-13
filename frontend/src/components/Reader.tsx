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
					{sentence.tokens.map((token, tokenIndex) => (
						<Fragment key={tokenIndex}>
							{tokenIndex > 0 ? " " : null}
							<span
								className={
									selected !== null &&
									selected.sentence === sentence.index &&
									selected.token === tokenIndex
										? "word selected"
										: "word"
								}
								id={`word-${sentence.index}-${tokenIndex}`}
								data-sentence={sentence.index}
								data-token={tokenIndex}
								data-story={storyId ?? ""}
								onClick={() => {
									onSelect(sentence.index, tokenIndex);
								}}
							>
								{token}
							</span>
						</Fragment>
					))}
				</p>
			))}
		</article>
	);
}
