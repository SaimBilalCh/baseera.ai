"use client";

import React, { useEffect, useState, useCallback } from "react";
import {
  Loader2,
  Star,
  ChevronLeft,
  ChevronRight,
  Send,
  MessageSquare,
} from "lucide-react";
import { toast } from "sonner";
import { useAuth } from "@/components/AuthProvider";
import { fetchApi } from "@/lib/api";

interface ReviewItem {
  id: number;
  rating: number;
  comment: string;
  name: string | null;
  created_at: string;
}

interface ReviewsResponse {
  reviews: ReviewItem[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

interface AverageResponse {
  average: number;
  count: number;
}

function StarRating({
  rating,
  size = 18,
  className = "",
}: {
  rating: number;
  size?: number;
  className?: string;
}) {
  return (
    <div className={`flex items-center gap-0.5 ${className}`}>
      {[1, 2, 3, 4, 5].map((i) => {
        const fill = rating >= i ? 1 : rating >= i - 0.5 ? 0.5 : 0;
        return (
          <div key={i} className="relative" style={{ width: size, height: size }}>
            <Star size={size} className="text-gray-200" fill="currentColor" />
            {fill > 0 && (
              <div className="absolute inset-0 overflow-hidden" style={{ width: `${fill * 100}%` }}>
                <Star size={size} className="text-amber-400" fill="currentColor" />
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}

function InteractiveStarRating({
  value,
  onChange,
}: {
  value: number;
  onChange: (v: number) => void;
}) {
  const [hover, setHover] = useState(0);

  return (
    <div className="flex items-center gap-1">
      {[1, 2, 3, 4, 5].map((i) => (
        <button
          key={i}
          type="button"
          onMouseEnter={() => setHover(i)}
          onMouseLeave={() => setHover(0)}
          onClick={() => onChange(i)}
          className="p-0.5 transition-transform hover:scale-110 focus:outline-none"
          aria-label={`Rate ${i} star${i > 1 ? "s" : ""}`}
        >
          <Star
            size={28}
            className={(hover || value) >= i ? "text-amber-400" : "text-gray-300"}
            fill="currentColor"
          />
        </button>
      ))}
    </div>
  );
}

export default function ReviewsPage() {
  const { user } = useAuth();

  const [avgData, setAvgData] = useState<AverageResponse>({ average: 0, count: 0 });
  const [avgLoading, setAvgLoading] = useState(true);

  const [reviews, setReviews] = useState<ReviewItem[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [reviewsLoading, setReviewsLoading] = useState(true);

  const [formRating, setFormRating] = useState(0);
  const [formComment, setFormComment] = useState("");
  const [formSubmitting, setFormSubmitting] = useState(false);
  const [formEmail, setFormEmail] = useState("");

  const pageSize = 10;

  const fetchAverage = useCallback(async () => {
    try {
      const res = await fetchApi("/reviews/average");
      if (res.ok) setAvgData(await res.json());
    } catch {
      /* silent */
    } finally {
      setAvgLoading(false);
    }
  }, []);

  const fetchReviews = useCallback(
    async (p: number) => {
      setReviewsLoading(true);
      try {
        const res = await fetchApi(`/reviews?page=${p}&page_size=${pageSize}`);
        if (res.ok) {
          const data: ReviewsResponse = await res.json();
          setReviews(data.reviews);
          setTotal(data.total);
          setTotalPages(data.total_pages);
          setPage(data.page);
        }
      } catch {
        /* silent */
      } finally {
        setReviewsLoading(false);
      }
    },
    [pageSize]
  );

  useEffect(() => {
    fetchAverage();
    fetchReviews(1);
  }, [fetchAverage, fetchReviews]);

  useEffect(() => {
    if (user?.email) setFormEmail(user.email);
  }, [user]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    if (formRating < 1 || formRating > 5) {
      toast.error("Please select a star rating.");
      return;
    }
    if (!formComment.trim()) {
      toast.error("Please write a comment.");
      return;
    }
    if (formComment.trim().length > 2000) {
      toast.error("Comment must be 2000 characters or fewer.");
      return;
    }

    setFormSubmitting(true);
    try {
      const res = await fetchApi("/reviews", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          email: formEmail,
          rating: formRating,
          comment: formComment.trim(),
        }),
      });

      const data = await res.json();

      if (res.ok) {
        toast.success("Review submitted! Thank you for your feedback.");
        setFormRating(0);
        setFormComment("");
        fetchAverage();
        fetchReviews(1);
      } else {
        toast.error(data.detail || "Failed to submit review.");
      }
    } catch {
      toast.error("Something went wrong. Please try again.");
    } finally {
      setFormSubmitting(false);
    }
  };

  return (
    <div className="pb-20 max-w-4xl mx-auto w-full px-4 sm:px-6">
      {/* Page Header */}
      <div className="mb-8">
        <h1 className="text-3xl sm:text-4xl font-extrabold text-(--primary) tracking-tight">
          Reviews
        </h1>
        <p className="text-(--primary)/70 font-medium text-sm mt-1">
          See what others think and share your experience with Baseera AI.
        </p>
      </div>

      {/* Average Rating Card */}
      <div className="glass-panel rounded-2xl p-8 mb-8 text-center">
        {avgLoading ? (
          <div className="py-6 flex justify-center">
            <Loader2 className="animate-spin text-(--primary) size-8" />
          </div>
        ) : (
          <>
            <div className="text-5xl sm:text-6xl font-black text-(--primary) mb-3">
              {avgData.average > 0 ? avgData.average.toFixed(1) : "\u2014"}
              <span className="text-2xl font-bold text-(--primary)/40 ml-1">
                / 5
              </span>
            </div>
            {avgData.count > 0 && (
              <StarRating
                rating={avgData.average}
                size={24}
                className="justify-center mb-3"
              />
            )}
            <p className="text-sm font-semibold text-(--primary)/60">
              Based on {avgData.count}{" "}
              {avgData.count === 1 ? "review" : "reviews"}
            </p>
          </>
        )}
      </div>

      {/* Submit Review Form */}
      <div className="glass-panel rounded-2xl p-6 sm:p-8 mb-8">
        <h2 className="text-lg font-extrabold text-(--primary) mb-5">
          Submit a Review
        </h2>

        <form onSubmit={handleSubmit} className="space-y-5">
          {/* Email */}
          <div>
            <label
              htmlFor="review-email"
              className="block text-sm font-bold text-(--primary) mb-1.5"
            >
              Email Address
            </label>
            <input
              id="review-email"
              type="email"
              value={formEmail}
              onChange={(e) => setFormEmail(e.target.value)}
              readOnly={!!user?.email}
              required
              className="w-full px-4 py-3 rounded-xl bg-white/50 border border-(--primary)/15 text-(--primary) text-sm font-medium placeholder:text-(--primary)/30 outline-none focus:ring-2 focus:ring-(--primary)/30 focus:border-(--primary)/30 transition-all"
              placeholder="you@example.com"
            />
            {user?.email && (
              <p className="text-[11px] text-(--primary)/40 mt-1 font-medium">
                Pre-filled from your account
              </p>
            )}
          </div>

          {/* Rating */}
          <div>
            <label className="block text-sm font-bold text-(--primary) mb-1.5">
              Rating
            </label>
            <InteractiveStarRating value={formRating} onChange={setFormRating} />
          </div>

          {/* Comment */}
          <div>
            <label
              htmlFor="review-comment"
              className="block text-sm font-bold text-(--primary) mb-1.5"
            >
              Your Feedback
            </label>
            <textarea
              id="review-comment"
              value={formComment}
              onChange={(e) => setFormComment(e.target.value)}
              required
              rows={4}
              maxLength={2000}
              className="w-full px-4 py-3 rounded-xl bg-white/50 border border-(--primary)/15 text-(--primary) text-sm font-medium placeholder:text-(--primary)/30 outline-none focus:ring-2 focus:ring-(--primary)/30 focus:border-(--primary)/30 transition-all resize-none"
              placeholder="Share your experience \u2014 criticism and suggestions are welcome..."
            />
            <p className="text-[11px] text-(--primary)/40 mt-1 text-right font-medium">
              {formComment.length} / 2000
            </p>
          </div>

          <button
            type="submit"
            disabled={formSubmitting}
            className="inline-flex items-center gap-2 px-6 py-3 rounded-xl bg-(--primary) text-white font-bold text-sm shadow-md shadow-(--primary)/20 hover:bg-(--primary)/90 active:scale-95 transition-all disabled:opacity-50 disabled:cursor-not-allowed disabled:active:scale-100"
          >
            {formSubmitting ? (
              <Loader2 size={16} className="animate-spin" />
            ) : (
              <Send size={16} />
            )}
            {formSubmitting ? "Submitting..." : "Submit Review"}
          </button>
        </form>
      </div>

      {/* Reviews List */}
      <div>
        <div className="flex items-center justify-between mb-5">
          <h2 className="text-lg font-extrabold text-(--primary)">
            All Reviews
          </h2>
          {total > 0 && (
            <span className="text-xs font-bold px-2.5 py-1 rounded-full bg-(--primary)/10 text-(--primary)">
              {total}
            </span>
          )}
        </div>

        {reviewsLoading ? (
          <div className="py-12 flex justify-center">
            <Loader2 className="animate-spin text-(--primary) size-8" />
          </div>
        ) : reviews.length === 0 ? (
          <div className="glass-panel rounded-2xl p-10 text-center">
            <div className="w-14 h-14 mx-auto mb-4 rounded-2xl bg-(--primary)/10 flex items-center justify-center">
              <MessageSquare size={28} className="text-(--primary)/40" />
            </div>
            <h3 className="text-base font-bold text-(--primary) mb-2">
              No reviews yet
            </h3>
            <p className="text-sm text-(--primary)/60 max-w-xs mx-auto">
              Be the first to share your experience with Baseera AI.
            </p>
          </div>
        ) : (
          <div className="space-y-4">
            {reviews.map((review) => (
              <div
                key={review.id}
                className="glass-panel rounded-2xl p-5 sm:p-6"
              >
                <div className="flex items-start justify-between gap-4 mb-3">
                  <div className="flex items-center gap-3">
                    <div className="w-9 h-9 rounded-full bg-(--primary)/10 flex items-center justify-center text-(--primary) font-bold text-sm shrink-0">
                      {(review.name || "A").charAt(0).toUpperCase()}
                    </div>
                    <div>
                      <p className="font-bold text-sm text-(--primary)">
                        {review.name || "Anonymous User"}
                      </p>
                      <p className="text-[11px] text-(--primary)/40 font-medium">
                        {new Date(review.created_at).toLocaleDateString(
                          undefined,
                          {
                            year: "numeric",
                            month: "short",
                            day: "numeric",
                          }
                        )}
                      </p>
                    </div>
                  </div>
                  <StarRating rating={review.rating} size={16} />
                </div>
                <p className="text-sm text-(--primary)/80 leading-relaxed whitespace-pre-wrap">
                  {review.comment}
                </p>
              </div>
            ))}
          </div>
        )}

        {/* Pagination */}
        {totalPages > 1 && (
          <div className="flex items-center justify-center gap-3 mt-8">
            <button
              onClick={() => fetchReviews(page - 1)}
              disabled={page <= 1}
              className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl border border-(--primary)/15 text-sm font-bold text-(--primary) hover:bg-white/50 transition-all disabled:opacity-30 disabled:cursor-not-allowed"
            >
              <ChevronLeft size={16} />
              Previous
            </button>
            <span className="text-sm font-bold text-(--primary)/60">
              Page {page} of {totalPages}
            </span>
            <button
              onClick={() => fetchReviews(page + 1)}
              disabled={page >= totalPages}
              className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl border border-(--primary)/15 text-sm font-bold text-(--primary) hover:bg-white/50 transition-all disabled:opacity-30 disabled:cursor-not-allowed"
            >
              Next
              <ChevronRight size={16} />
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
