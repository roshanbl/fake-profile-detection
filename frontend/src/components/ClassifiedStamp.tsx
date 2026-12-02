export function ClassifiedStamp({ verdict }: { verdict: string }) {
  const v = verdict.toUpperCase();
  if (v === "SUSPICIOUS") {
    return (
      <span className="font-stamp inline-block -rotate-2 border-2 border-[#9E1B1B] px-2.5 py-0.5 text-xs font-bold uppercase text-[#9E1B1B]">
        [ SUSPICIOUS ]
      </span>
    );
  }
  if (v === "GENUINE INDICATORS") {
    return (
      <span className="font-stamp inline-block -rotate-1 border-2 border-[#1F5E34] px-2.5 py-0.5 text-xs font-bold uppercase text-[#1F5E34]">
        [ GENUINE INDICATORS ]
      </span>
    );
  }
  return (
    <span className="font-stamp inline-block border-2 border-[#8F590A] px-2.5 py-0.5 text-xs font-bold uppercase text-[#8F590A]">
      [ INCONCLUSIVE ]
    </span>
  );
}
