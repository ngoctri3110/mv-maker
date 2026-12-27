import { Composition, Still } from "remotion";
import { CastSheet } from "./Chibi";
import { Listing, ListingProps } from "./Video";
import { FPS } from "./timeline";

// Props come from listings/<slug>/build/props.json (python make.py build <slug>).
export const RemotionRoot: React.FC = () => (
  <>
  <Still id="CastSheet" component={CastSheet} width={1200} height={3000} />
  <Composition
    id="Listing"
    component={Listing}
    fps={FPS}
    width={1080}
    height={1920}
    durationInFrames={60}
    defaultProps={{} as ListingProps}
    calculateMetadata={({ props }) => ({ durationInFrames: props.totalFrames ?? 60 })}
  />
  </>
);
